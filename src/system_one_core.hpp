#pragma once
#include "json.hpp"
#include <algorithm>
#include <cmath>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace system_one {
using json = nlohmann::ordered_json;
struct Error : std::runtime_error { int http; std::string code; Error(int h,std::string c,std::string m):std::runtime_error(m),http(h),code(std::move(c)){} };
inline void require(bool ok, int http, const char * code, const char * message) { if(!ok) throw Error(http,code,message); }
inline bool structured(const json &x) {return x.is_string()||x.is_object()||x.is_array();}
inline json parse_strict(const std::string &body) {
 std::vector<std::set<std::string>> keys;
 auto cb=[&](int, json::parse_event_t ev,json &value) {
  if(ev==json::parse_event_t::object_start) keys.emplace_back();
  else if(ev==json::parse_event_t::key) {if(keys.empty() || !keys.back().insert(value.get<std::string>()).second) throw Error(400,"INVALID_JSON","Duplicate JSON key");}
  else if(ev==json::parse_event_t::object_end) {if(!keys.empty())keys.pop_back();}
  return true;
 };
 try { return json::parse(body,cb,true,false); }
 catch(const Error &){throw;} catch(const std::exception &){throw Error(400,"INVALID_JSON","Malformed JSON");}
}
struct Question {std::string id,type;json input;std::vector<std::string> keys;json legend;};
struct Request {json state;std::vector<Question> questions;};
inline Request validate(const json &body) {
 require(body.is_object(),400,"INVALID_REQUEST","Expected an object");
 require(body.contains("state") && structured(body["state"]),422,"INVALID_STATE","state must be text, object, or array");
 require(body.contains("questions") && body["questions"].is_object() && !body["questions"].empty(),422,"INVALID_QUESTIONS","questions must be a nonempty object");
 if(body.contains("model")) require(body["model"].is_string() && body["model"]=="myslm-1.5b-q4",422,"UNKNOWN_MODEL","Unknown model");
 if(body.contains("stream")) require(body["stream"].is_boolean() && body["stream"]==false,422,"UNSUPPORTED","Streaming is not supported");
 Request request;request.state=body["state"];
 for(auto it=body["questions"].begin();it!=body["questions"].end();++it) {
  require(!it.key().empty(),422,"INVALID_QUESTION","Empty question ID"); const auto &q=it.value();
  require(q.is_object() && q.contains("type") && q["type"].is_string() && q.contains("instructions") && structured(q["instructions"]),422,"INVALID_QUESTION","Invalid question");
  Question x;x.id=it.key();x.type=q["type"].get<std::string>();x.input=q;
  if(x.type=="noul") {
   if(q.contains("criteria")&&!q["criteria"].is_null()) {require(q["criteria"].is_object(),422,"INVALID_CRITERIA","Invalid Noul criteria");for(auto v=q["criteria"].begin();v!=q["criteria"].end();++v)require((v.key()=="true"||v.key()=="false")&&structured(v.value()),422,"INVALID_CRITERIA","Invalid Noul criteria");}
   x.keys={"false","true"};
  } else if(x.type=="choice") {
   require(q.contains("criteria")&&q["criteria"].is_object()&&q["criteria"].size()>=2&&q["criteria"].size()<=255,422,"INVALID_CRITERIA","Choice requires 2 to 255 options");
   for(auto v=q["criteria"].begin();v!=q["criteria"].end();++v){require(!v.key().empty()&&(v.value().is_null()||structured(v.value())),422,"INVALID_CRITERIA","Invalid Choice option");x.keys.push_back(v.key());}
  } else if(x.type=="score") {
   require(q.contains("criteria")&&q["criteria"].is_array()&&q["criteria"].size()>=2&&q["criteria"].size()<=10,422,"INVALID_CRITERIA","Score requires 2 to 10 levels");
   x.legend=json::object();for(size_t i=0;i<q["criteria"].size();++i){require(structured(q["criteria"][i]),422,"INVALID_CRITERIA","Invalid Score level");auto key=std::to_string(i);x.keys.push_back(key);x.legend[key]=q["criteria"][i];}
  } else throw Error(422,"UNSUPPORTED_TYPE","Unsupported question type");
  request.questions.push_back(std::move(x));
 }
 return request;
}
inline std::string question_identity(const json &q) {
 nlohmann::json canonical=nlohmann::json::object();canonical["type"]=q.at("type").get<std::string>();canonical["instructions"]=nlohmann::json::parse(q.at("instructions").dump());
 if(q.contains("criteria")) {if(q["type"]=="choice" && q["criteria"].is_object()){canonical["criteria_ordered"]=nlohmann::json::array();for(auto it=q["criteria"].begin();it!=q["criteria"].end();++it)canonical["criteria_ordered"].push_back({it.key(),nlohmann::json::parse(it.value().dump())});}else canonical["criteria"]=nlohmann::json::parse(q["criteria"].dump());}
 return canonical.dump();
}
inline std::vector<double> softmax(const std::vector<double>& scores,double temperature) {
 require(scores.size()>=2&&std::isfinite(temperature)&&temperature>0,500,"INVALID_PROFILE","Invalid calibration parameters");
 double max=-INFINITY;for(double x:scores){require(std::isfinite(x),500,"INVALID_SCORE","Non-finite score");max=std::max(max,x/temperature);}
 std::vector<double> p;double sum=0;for(double x:scores){double z=std::exp(x/temperature-max);p.push_back(z);sum+=z;}
 require(std::isfinite(sum)&&sum>0,500,"INVALID_SCORE","Invalid normalization");for(double &x:p)x/=sum;return p;
}
inline json answer(const Question&q,const std::vector<double>&p) {
 require(p.size()==q.keys.size()&&p.size()>=2,500,"INVALID_DISTRIBUTION","Invalid distribution size");double sum=0;for(double x:p){require(std::isfinite(x)&&x>=0&&x<=1,500,"INVALID_DISTRIBUTION","Invalid probability");sum+=x;}require(std::fabs(sum-1)<=1e-6,500,"INVALID_DISTRIBUTION","Invalid probability sum");
 if(q.type=="noul")return {{"type","noul"},{"noul",p[1]}};
 json probs=json::object();for(size_t i=0;i<p.size();++i)probs[q.keys[i]]=p[i];auto m=std::distance(p.begin(),std::max_element(p.begin(),p.end()));
 if(q.type=="choice") {double n=p.size(),conf=(p[m]-1/n)/(1-1/n);return {{"type","choice"},{"choice",q.keys[m]},{"probabilities",probs},{"confidence",conf}};}
 double score=0,spread=0,mad=0;for(size_t i=0;i<p.size();++i){score+=i*p[i];spread+=p[i]*std::fabs(double(i)-m);mad+=std::fabs(double(i)-(p.size()-1)/2.0);}mad/=p.size();
 return {{"type","score"},{"score",score},{"legend",q.legend},{"probabilities",probs},{"confidence",std::max(0.0,1-spread/mad)}};
}
}
