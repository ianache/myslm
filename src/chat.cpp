#include "llama.h"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using Turn = std::pair<std::string,std::string>;
static const std::string system_message="Responde en español de forma clara y concisa.";
static void quiet(enum ggml_log_level,const char *,void *) {}
static std::string format(const llama_model * model,const std::vector<Turn> & history,const std::string & input) {
  std::vector<llama_chat_message> msgs{{"system",system_message.c_str()}};
  for(const auto & t:history){msgs.push_back({"user",t.first.c_str()});msgs.push_back({"assistant",t.second.c_str()});}
  msgs.push_back({"user",input.c_str()});
  auto tmpl=llama_model_chat_template(model,nullptr); if(!tmpl)throw std::runtime_error("Sin plantilla de chat");
  int n=llama_chat_apply_template(tmpl,msgs.data(),msgs.size(),true,nullptr,0);if(n<0)throw std::runtime_error("Error de plantilla");
  std::vector<char> buf(n+1);if(llama_chat_apply_template(tmpl,msgs.data(),msgs.size(),true,buf.data(),buf.size())<0)throw std::runtime_error("Error de plantilla");return std::string(buf.data(),n);
}

static std::vector<llama_token> prompt_tokens(const llama_model * m, const llama_vocab * v, const std::vector<Turn> & h, const std::string & input) {
  std::vector<llama_chat_message> msgs{{"system",system_message.c_str()}};
  for (const auto & t:h) { msgs.push_back({"user",t.first.c_str()}); msgs.push_back({"assistant",t.second.c_str()}); }
  msgs.push_back({"user",input.c_str()});
  const char * tmpl=llama_model_chat_template(m,nullptr);
  if (!tmpl) throw std::runtime_error("El modelo no incluye plantilla de chat");
  int n=llama_chat_apply_template(tmpl,msgs.data(),msgs.size(),true,nullptr,0);
  if (n<0) throw std::runtime_error("No se pudo aplicar la plantilla");
  std::vector<char> text(n+1);
  if (llama_chat_apply_template(tmpl,msgs.data(),msgs.size(),true,text.data(),text.size())<0) throw std::runtime_error("Error de plantilla");
  int count=llama_tokenize(v,text.data(),n,nullptr,0,true,true);
  if (count>=0) throw std::runtime_error("Error de tokenización");
  std::vector<llama_token> tokens(-count);
  count=llama_tokenize(v,text.data(),n,tokens.data(),tokens.size(),true,true);
  if (count<0) throw std::runtime_error("Error de tokenización");
  tokens.resize(count); return tokens;
}

// Cada candidato es una copia: rechazar un turno nunca modifica el historial.
static bool fit_prompt(const llama_model * model, const llama_vocab * vocab, std::vector<Turn> & candidate, const std::string & input, std::vector<llama_token> & tokens, bool & trimmed) {
  tokens=prompt_tokens(model,vocab,candidate,input); trimmed=false;
  while(tokens.size()>1792 && !candidate.empty()) {candidate.erase(candidate.begin());trimmed=true;tokens=prompt_tokens(model,vocab,candidate,input);}
  return tokens.size()<=1792;
}
static int audit_boundaries(const llama_model * model, const llama_vocab * vocab) {
  auto make=[](int n){std::string s="Responde solo sí. ";for(int i=0;i<n;++i)s+=" gato";return s;};
  std::vector<Turn> empty; int lo=0,hi=3000;
  while(lo<hi){int mid=(lo+hi)/2; if(prompt_tokens(model,vocab,empty,make(mid)).size()<1792)lo=mid+1;else hi=mid;}
  int repetitions=lo;std::string suffix="";auto exact=make(lo);auto n=prompt_tokens(model,vocab,empty,exact).size();
  if(n!=1792 && lo>0) {repetitions=lo-1;for(const std::string & tail:std::vector<std::string>{" a"," b"," c"," 1"," x","!"}) {auto trial=make(repetitions)+tail;if(prompt_tokens(model,vocab,empty,trial).size()==1792){exact=trial;suffix=tail;n=1792;break;}}}
  auto excess=make(lo);auto n2=prompt_tokens(model,vocab,empty,excess).size();
  if(n2==1792){excess=make(lo+1);n2=prompt_tokens(model,vocab,empty,excess).size();}
  std::vector<Turn> candidate;std::vector<llama_token> tokens;bool trimmed=false;
  bool accepted=fit_prompt(model,vocab,candidate,exact,tokens,trimmed);
  std::vector<Turn> history{{"Mi clave de prueba es LUNA42","LUNA42"}};
  candidate=history; bool rejected=!fit_prompt(model,vocab,candidate,excess,tokens,trimmed);
  bool unchanged=history.size()==1 && history[0].first=="Mi clave de prueba es LUNA42";
  candidate=history;bool fits=fit_prompt(model,vocab,candidate,exact,tokens,trimmed);
  bool complete_trim=fits && trimmed && candidate.empty();
  auto reset_prompt=prompt_tokens(model,vocab,empty,"Hola");
  std::vector<Turn> previous=history;auto old_prompt=prompt_tokens(model,vocab,previous,"Hola");
  bool reset_distinct=reset_prompt!=old_prompt && format(model,empty,"Hola").find("LUNA42")==std::string::npos;
  std::cout << "{\"exact_tokens\":" << n << ",\"excess_tokens\":" << n2 << ",\"fixture_repetitions\":" << repetitions << ",\"fixture_suffix\":\"" << suffix << "\",\"exact_accepted\":" << (accepted?"true":"false") << ",\"excess_rejected\":" << (rejected?"true":"false") << ",\"history_unchanged\":" << (unchanged?"true":"false") << ",\"complete_trim\":" << (complete_trim?"true":"false") << ",\"reset_distinct\":" << (reset_distinct?"true":"false") << "}" << std::endl;
  return n==1792 && n2==1793 && accepted && rejected && unchanged && complete_trim && reset_distinct ? 0 : 1;
}

static bool read_line(std::string & s, bool & overflow) {
  s.clear(); overflow=false; bool got=false; char c;
  while (std::cin.get(c)) {got=true; if(c=='\n') break; if(s.size()<65536) s+=c; else overflow=true;}
  if (!s.empty() && s.back()=='\r') s.pop_back(); return got;
}
int main(int argc,char ** argv) {
  std::string path,prompt; bool once=false, stress=false, audit=false, no_cache=false, test_commands=false, next_stress=false;
  for(int i=1;i<argc;i++) { std::string a=argv[i]; if(a=="--stress") {stress=true;continue;} if(a=="--audit-boundaries") {audit=true;continue;} if(a=="--no-cache") {no_cache=true;continue;} if(a=="--test-commands") {test_commands=true;continue;} if((a=="--model"||a=="--prompt") && i+1<argc) { if(a=="--model") path=argv[++i]; else {prompt=argv[++i];once=true;} } else {std::cerr<<"Argumento inválido: "<<a<<'\n';return 2;} }
  if(path.empty() || (once && (prompt.empty() || prompt.size()>65536))) {std::cerr<<"Modelo o entrada inválida\n";return 2;}
  llama_log_set(quiet,nullptr); llama_backend_init();
  auto mp=llama_model_default_params(); mp.n_gpu_layers=0;
  llama_model * model=llama_model_load_from_file(path.c_str(),mp);
  if(!model) {std::cerr<<"No se pudo cargar el modelo GGUF\n";llama_backend_free();return 1;}
  auto cp=llama_context_default_params(); cp.n_ctx=2048;cp.n_batch=128;cp.n_threads=2;cp.n_threads_batch=2;
  llama_context * ctx=llama_init_from_model(model,cp);
  if(!ctx) {std::cerr<<"No se pudo crear el contexto\n";llama_model_free(model);llama_backend_free();return 1;}
  const llama_vocab * vocab=llama_model_get_vocab(model); std::vector<Turn> history; std::vector<llama_token> cached; int rc=0;
  if(audit) {try {rc=audit_boundaries(model,vocab);} catch(const std::exception & e) {std::cerr<<e.what()<<"\n";rc=1;} llama_free(ctx);llama_model_free(model);llama_backend_free();return rc;}
  try { for(;;) {
    std::string input; bool too_long=false;
    if(once) input=prompt; else {std::cerr<<"> ";if(!read_line(input,too_long)) break;}
    if(too_long||input.empty()) {std::cerr<<"Entrada vacía o superior a 64 KiB\n";if(once){rc=2;break;}continue;}
    if(!once && input=="/exit") break;
    if(!once && test_commands && input=="/stress") {next_stress=true;continue;}
    if(!once && input=="/reset") {history.clear();cached.clear();llama_kv_self_clear(ctx);std::cerr<<"Conversación reiniciada\n";continue;}
    auto candidate=history; std::vector<llama_token> tokens; bool trimmed=false;
    if(!fit_prompt(model,vocab,candidate,input,tokens,trimmed)) {std::cerr<<"La entrada supera el contexto disponible\n";if(once){rc=2;break;}continue;}
    if(trimmed) std::cerr<<"Aviso: se retiraron turnos antiguos\n";
    auto started=std::chrono::steady_clock::now(); int generated=0; double first_ms=-1;
    size_t common=0; while(!no_cache && common<cached.size() && common+1<tokens.size() && cached[common]==tokens[common]) ++common;
    if(!llama_kv_self_seq_rm(ctx,-1,common,-1)) { llama_kv_self_clear(ctx); common=0; }
    cached.resize(common);
    for(size_t p=common;p<tokens.size();p+=128) {int n=std::min<size_t>(128,tokens.size()-p);auto b=llama_batch_get_one(tokens.data()+p,n);if(llama_decode(ctx,b)) throw std::runtime_error("Falló la evaluación del prompt"); cached.insert(cached.end(),tokens.begin()+p,tokens.begin()+p+n);}
    std::string answer;
    for(int i=0;i<256;i++) {
      const float * logits=llama_get_logits_ith(ctx,-1);
      llama_token t=std::max_element(logits,logits+llama_vocab_n_tokens(vocab))-logits;
      if(llama_vocab_is_eog(vocab,t)) { if(!(stress||next_stress)) break; float best=-1.0e30f; for(int j=0;j<llama_vocab_n_tokens(vocab);j++) if(!llama_vocab_is_eog(vocab,j) && logits[j]>best) {best=logits[j];t=j;} }
      char buf[256];int n=llama_token_to_piece(vocab,t,buf,sizeof(buf),0,true);std::string piece;
      if(n<0){std::vector<char> big(-n);n=llama_token_to_piece(vocab,t,big.data(),big.size(),0,true);if(n<0)throw std::runtime_error("Error al decodificar token");piece.assign(big.data(),n);}else piece.assign(buf,n);
      if(generated==0) first_ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-started).count(); ++generated; answer+=piece;std::cout<<piece<<std::flush;auto b=llama_batch_get_one(&t,1);if(llama_decode(ctx,b))throw std::runtime_error("Falló la generación");cached.push_back(t);
    }
    std::cout<<std::endl;if(stress||next_stress) std::cerr<<"[stress: "<<generated<<" tokens generados]\n"; if(test_commands) {double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count();std::cerr<<"[test prompt_tokens="<<tokens.size()<<" generated="<<generated<<" first_ms="<<first_ms<<" seconds="<<sec<<"]\n";} next_stress=false;candidate.emplace_back(input,answer);history=std::move(candidate);if(once)break;
  }} catch(const std::exception & e) {std::cerr<<e.what()<<'\n';rc=1;}
  llama_free(ctx);llama_model_free(model);llama_backend_free();return rc;
}
