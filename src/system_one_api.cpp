#include "system_one_core.hpp"
#include "system_one_engine.hpp"
#include "httplib.h"
#include <openssl/evp.h>
#include <openssl/rand.h>
#include <atomic>
#include <chrono>
#include <csignal>
#include <thread>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <vector>
#ifdef __linux__
#include <unistd.h>
#endif
using namespace system_one;
static volatile std::sig_atomic_t stop_requested=0;
static void handle_stop(int){stop_requested=1;}
static constexpr const char *MODEL_SHA="6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e";
static constexpr const char *LLAMA_SHA="74d4f5b041ad837153b0e90fc864b8290e01d8d5";
static constexpr const char *TEMPLATE="myslm-index-v1";
static std::string read_small(const std::string &p,size_t max=1024*1024){std::ifstream f(p,std::ios::binary);if(!f)throw Error(500,"CONFIG_ERROR","Cannot read configuration");std::string x;char b[4096];while(f){f.read(b,sizeof b);x.append(b,(size_t)f.gcount());if(x.size()>max)throw Error(500,"CONFIG_ERROR","Configuration too large");}return x;}
static std::string sha256(const std::string &p){std::ifstream f(p,std::ios::binary);if(!f)throw Error(500,"CONFIG_ERROR","Cannot read file");EVP_MD_CTX *raw=EVP_MD_CTX_new();if(!raw)throw Error(500,"CONFIG_ERROR","Hash initialization failed");std::unique_ptr<EVP_MD_CTX,decltype(&EVP_MD_CTX_free)>ctx(raw,EVP_MD_CTX_free);if(EVP_DigestInit_ex(ctx.get(),EVP_sha256(),nullptr)!=1)throw Error(500,"CONFIG_ERROR","Hash initialization failed");char b[1024*1024];while(f){f.read(b,sizeof b);if(f.gcount()>0&&EVP_DigestUpdate(ctx.get(),b,(size_t)f.gcount())!=1)throw Error(500,"CONFIG_ERROR","Hash failed");}if(!f.eof())throw Error(500,"CONFIG_ERROR","Hash read failed");unsigned char out[EVP_MAX_MD_SIZE];unsigned int n=0;if(EVP_DigestFinal_ex(ctx.get(),out,&n)!=1)throw Error(500,"CONFIG_ERROR","Hash failed");std::ostringstream o;for(unsigned i=0;i<n;++i)o<<std::hex<<std::setw(2)<<std::setfill('0')<<(int)out[i];return o.str();}
static std::string random_id(){unsigned char x[16];if(RAND_bytes(x,sizeof x)!=1)throw Error(500,"RANDOM_ERROR","Cannot create request ID");std::ostringstream o;for(auto b:x)o<<std::hex<<std::setw(2)<<std::setfill('0')<<(int)b;return o.str();}
static void require_cgroup(){
#ifdef __linux__
 std::ifstream in("/proc/self/cgroup");std::string line,path;while(std::getline(in,line))if(line.rfind("0::",0)==0)path=line.substr(3);
 require(!path.empty()&&path.find("..") == std::string::npos,500,"CGROUP_ERROR","Current cgroup is unavailable");
 auto group=std::string("/sys/fs/cgroup")+path;auto m=read_small(group+"/memory.max",128),sw=read_small(group+"/memory.swap.max",128);try {require(m.find("max")==std::string::npos&&std::stoull(m)<=2000000000ULL&&std::stoull(sw)==0,500,"CGROUP_ERROR","Memory limit or swap is not enforced");}catch(const Error&){throw;}catch(...){throw Error(500,"CGROUP_ERROR","Cannot verify cgroup limits");}
#else
 throw Error(500,"CGROUP_ERROR","Linux cgroup v2 is required");
#endif
}
struct Profile {json question;double temperature;std::string scope;};
static double number(const json &j,const char*k){require(j.contains(k)&&j[k].is_number(),500,"INVALID_PROFILE","Missing validation metric");double v=j[k].get<double>();require(std::isfinite(v),500,"INVALID_PROFILE","Invalid validation metric");return v;}
static Profile load_profile(const std::string &path,const std::string &binary_sha,bool experimental){
 auto p=parse_strict(read_small(path));require(p.is_object()&&p.value("schema_version",0)==1&&p.value("model_sha256",std::string())==MODEL_SHA&&p.value("engine_sha256",std::string())==binary_sha&&p.value("llama_commit",std::string())==LLAMA_SHA&&p.value("template_version",std::string())==TEMPLATE,500,"INVALID_PROFILE","Profile does not match this engine");
 require(p.contains("question")&&p["question"].is_object(),500,"INVALID_PROFILE","Profile has no question");validate(json({{"state",""},{"questions",{{"check",p["question"]}}}}));auto scope=p.value("scope",std::string());require(scope=="real_reviewed"||(experimental&&scope=="synthetic_reviewed"),500,"INVALID_PROFILE","Profile scope is not allowed");double temperature=number(p,"temperature");require(temperature>0&&temperature<=100,500,"INVALID_PROFILE","Invalid temperature");
 require(p.contains("validation")&&p["validation"].is_object(),500,"INVALID_PROFILE","Missing validation");const auto &v=p["validation"];
 require(v.value("passed",false)&&v.value("bin_support_sufficient",false)&&v.value("scope",std::string())==scope&&v.value("human_reviewed",false)&&v.value("thresholds_approved",false)&&v.value("split_by_family",false)&&v.value("frozen_before_test",false)&&v.value("reviewers_min",0)>=2&&v.value("test_cases",0)>=300,500,"INVALID_PROFILE","Incomplete review evidence");
 require(number(v,"ece_upper_95")<=.10&&number(v,"ece_upper_95")>=0&&number(v,"macro_f1")>=.70&&number(v,"macro_f1")<=1&&number(v,"min_recall")>=.60&&number(v,"min_recall")<=1&&number(v,"brier_delta")<=.01,500,"INVALID_PROFILE","Validation thresholds failed");
 require(v.contains("class_counts")&&v["class_counts"].is_array(),500,"INVALID_PROFILE","Missing class counts");auto type=p["question"].value("type",std::string());size_t expected=type=="noul"?2:(p["question"].contains("criteria")?p["question"]["criteria"].size():0);require(v["class_counts"].size()==expected&&expected>=2,500,"INVALID_PROFILE","Class counts do not match");for(const auto &count:v["class_counts"])require(count.is_number_integer()&&count.get<int>()>=30,500,"INVALID_PROFILE","Insufficient class support");
 if(type=="score")require(v.value("score_mae_approved",false)&&v.value("score_mae_pass",false),500,"INVALID_PROFILE","Score MAE not approved");
 // Signed identities are not inferred: artifacts must be protected and reviewed by the operator.
 require(p.contains("dataset_sha256")&&p["dataset_sha256"].is_string()&&p.contains("report_sha256")&&p["report_sha256"].is_string()&&p.contains("dataset_file")&&p["dataset_file"].is_string()&&p.contains("report_file")&&p["report_file"].is_string(),500,"INVALID_PROFILE","Evidence files and hashes required");
 auto local_file=[&](const std::string &name){require(!name.empty()&&name!="."&&name!=".."&&name.find('/')==std::string::npos&&name.find('\\')==std::string::npos,500,"INVALID_PROFILE","Invalid evidence file name");auto slash=path.find_last_of("/\\");return (slash==std::string::npos?std::string():path.substr(0,slash+1))+name;};
 auto dataset=local_file(p["dataset_file"].get<std::string>()),report=local_file(p["report_file"].get<std::string>());
 require(sha256(dataset)==p["dataset_sha256"].get<std::string>()&&sha256(report)==p["report_sha256"].get<std::string>(),500,"INVALID_PROFILE","Evidence hash mismatch");auto review=parse_strict(read_small(report));require(review==v,500,"INVALID_PROFILE","Validation report differs from profile");
 return {p["question"],temperature,scope};
}
int main(int argc,char **argv){
 try {
  std::string model;int port=8080;bool experimental=false,research=false,no_cache=false,research_http=false;std::vector<std::string>paths;
  for(int i=1;i<argc;i++){std::string a=argv[i];if(a=="--model"&&i+1<argc)model=argv[++i];else if(a=="--profile"&&i+1<argc)paths.emplace_back(argv[++i]);else if(a=="--port"&&i+1<argc){try{port=std::stoi(argv[++i]);}catch(...){throw Error(400,"ARGUMENT_ERROR","Invalid port");}}else if(a=="--experimental")experimental=true;else if(a=="--research-score")research=true;else if(a=="--no-cache")no_cache=true;else if(a=="--research-http")research_http=true;else throw Error(400,"ARGUMENT_ERROR","Invalid argument");}
  require(!model.empty()&&port>0&&port<65536&&(!research||experimental)&&(!research_http||experimental)&&(!no_cache||research),400,"ARGUMENT_ERROR","Model, valid port and explicit research flag required");require_cgroup();require(sha256(model)==MODEL_SHA,500,"MODEL_ERROR","Model hash mismatch");std::string binary_sha=sha256("/proc/self/exe");
  std::vector<Profile> profiles;for(auto &p:paths)profiles.push_back(load_profile(p,binary_sha,experimental));Engine engine(model);std::mutex inference;
  if(research){std::string line;while(std::getline(std::cin,line)){try{require(line.size()<=65536,413,"BODY_TOO_LARGE","Research input exceeds limit");auto request=validate(parse_strict(line));require(request.questions.size()==1,422,"INVALID_QUESTIONS","Research mode requires one question");auto candidates=engine.prepare(request.state,request.questions[0]);uint64_t usage=0;auto scores=engine.score(candidates,std::chrono::steady_clock::now()+std::chrono::minutes(10),usage,no_cache);json out={{"calibration_status","uncalibrated_research_only"},{"candidate_keys",request.questions[0].keys},{"raw_log_scores",scores},{"input_tokens",usage}};std::cout<<out.dump()<<std::endl;}catch(const Error&e){std::cout<<json({{"error",{{"code",e.code},{"message",e.what()}}}}).dump()<<std::endl;}}return 0;}
  httplib::Server server;server.new_task_queue=[] {return new httplib::ThreadPool(2,4);};server.set_payload_max_length(65536);server.set_read_timeout(10);server.set_write_timeout(10);server.set_keep_alive_max_count(1);
  server.Get("/healthz",[](const httplib::Request&,httplib::Response&r){r.set_content("{\"status\":\"ok\"}","application/json");});
  server.Get("/readyz",[&](const httplib::Request&,httplib::Response&r){r.status=profiles.empty()?503:200;r.set_content(profiles.empty()?"{\"status\":\"not_ready\"}":"{\"status\":\"ready\"}","application/json");});
  server.Post("/v1/systemone",[&](const httplib::Request&req,httplib::Response&res){try {
   std::string id=random_id();require(req.has_header("Content-Type")&&req.get_header_value("Content-Type").find("application/json")==0,415,"UNSUPPORTED_MEDIA_TYPE","Content-Type must be application/json");auto request=validate(parse_strict(req.body));std::vector<const Profile*> selected;bool synthetic=false;
   for(const auto&q:request.questions){const Profile*found=nullptr;for(const auto&p:profiles)if(question_identity(p.question)==question_identity(q.input)){found=&p;break;}if(!found)throw Error(503,"CALIBRATION_UNAVAILABLE","No validated calibration profile for this question");selected.push_back(found);synthetic|=found->scope=="synthetic_reviewed";}
   std::unique_lock<std::mutex> lock(inference,std::try_to_lock);if(!lock.owns_lock())throw Error(429,"BUSY","Inference is busy");
   for(const auto&q:request.questions)engine.prepare(request.state,q);
   json result={{"model","myslm-1.5b-q4"},{"answers",json::object()}};uint64_t usage=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::minutes(10);
   for(size_t i=0;i<request.questions.size();++i){const auto&q=request.questions[i];auto candidates=engine.prepare(request.state,q);auto scores=engine.score(candidates,deadline,usage);auto p=softmax(scores,selected[i]->temperature);result["answers"][q.id]=answer(q,p);}
   result["usage"]={{"input_tokens",usage},{"output_tokens",0}};res.set_header("X-Request-Id",id);res.set_header("X-MySLM-Calibration-Scope",synthetic?"synthetic-reviewed-experimental":"real-reviewed");res.set_content(result.dump(),"application/json");
  }catch(const Error&e){res.status=e.http;res.set_content(json({{"error",{{"code",e.code},{"message",e.what()}}}}).dump(),"application/json");}catch(const std::exception&){res.status=500;res.set_content("{\"error\":{\"code\":\"INTERNAL_ERROR\"}}","application/json");}});
  if(research_http)server.Post("/internal/research-score",[&](const httplib::Request&req,httplib::Response&res){try{
   require(req.has_header("Content-Type")&&req.get_header_value("Content-Type").find("application/json")==0,415,"UNSUPPORTED_MEDIA_TYPE","Content-Type must be application/json");auto request=validate(parse_strict(req.body));require(request.questions.size()==1,422,"INVALID_QUESTIONS","Research mode requires one question");std::unique_lock<std::mutex>lock(inference,std::try_to_lock);if(!lock.owns_lock())throw Error(429,"BUSY","Inference is busy");auto candidates=engine.prepare(request.state,request.questions[0]);uint64_t usage=0;auto scores=engine.score(candidates,std::chrono::steady_clock::now()+std::chrono::minutes(10),usage);json out={{"calibration_status","uncalibrated_research_only"},{"candidate_keys",request.questions[0].keys},{"raw_log_scores",scores},{"input_tokens",usage}};res.set_content(out.dump(),"application/json");
  }catch(const Error&e){res.status=e.http;res.set_content(json({{"error",{{"code",e.code},{"message",e.what()}}}}).dump(),"application/json");}catch(const std::exception&){res.status=500;res.set_content("{\"error\":{\"code\":\"INTERNAL_ERROR\"}}","application/json");}});
  server.set_error_handler([](const httplib::Request&,httplib::Response&r){if(r.body.empty())r.set_content("{\"error\":{\"code\":\"HTTP_ERROR\"}}","application/json");});
  std::signal(SIGTERM,handle_stop);std::signal(SIGINT,handle_stop);std::atomic<bool> finished{false};std::thread watcher([&]{while(!finished.load()){if(stop_requested){server.stop();return;}std::this_thread::sleep_for(std::chrono::milliseconds(100));}});bool ok=server.listen("127.0.0.1",port);finished=true;watcher.join();if(!ok)throw Error(500,"LISTEN_ERROR","Could not bind loopback");return 0;
 }catch(const Error&e){std::cerr<<e.code<<": "<<e.what()<<std::endl;return 1;}catch(const std::exception&){std::cerr<<"INTERNAL_ERROR"<<std::endl;return 1;}
}
