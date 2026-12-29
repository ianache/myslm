#include "system_one_core.hpp"
#include <cassert>
#include <cmath>
#include <iostream>
using namespace system_one;
int main(){
 auto body=parse_strict(R"({"state":"Hola","questions":{"a":{"type":"noul","instructions":"¿Sí?"},"b":{"type":"choice","instructions":"elige","criteria":{"x":"X","y":"Y"}},"c":{"type":"score","instructions":"grado","criteria":["bajo","medio","alto"]}}})");auto r=validate(body);assert(r.questions.size()==3);
 auto n=answer(r.questions[0],{.14,.86});assert(n["noul"]==.86&&!n.contains("confidence"));
 auto c=answer(r.questions[1],{.82,.18});assert(c["choice"]=="x"&&std::fabs(c["confidence"].get<double>()-.64)<1e-10);
 auto z=answer(r.questions[2],{.1,.7,.2});assert(std::fabs(z["score"].get<double>()-1.1)<1e-10&&std::fabs(z["confidence"].get<double>()-.55)<1e-10);
 auto choice_uniform=answer(r.questions[1],{.5,.5});assert(std::fabs(choice_uniform["confidence"].get<double>())<1e-12&&choice_uniform["choice"]=="x");
 auto choice_certain=answer(r.questions[1],{1.,0.});assert(std::fabs(choice_certain["confidence"].get<double>()-1.)<1e-12);
 auto score_uniform=answer(r.questions[2],{1./3,1./3,1./3});assert(std::fabs(score_uniform["confidence"].get<double>())<1e-12);
 Question many;many.type="choice";for(int i=0;i<255;i++)many.keys.push_back(std::to_string(i));std::vector<double> uniform(255,1./255);auto result=answer(many,uniform);assert(result["probabilities"].size()==255&&std::fabs(result["confidence"].get<double>())<1e-12);
 Question levels;levels.type="score";levels.legend=json::object();for(int i=0;i<10;i++){auto k=std::to_string(i);levels.keys.push_back(k);levels.legend[k]=k;}std::vector<double> certain(10,0);certain[9]=1;auto top=answer(levels,certain);assert(top["score"]==9&&top["confidence"]==1.);
 auto p=softmax({-1000,-1001},1);assert(std::fabs(p[0]+p[1]-1)<1e-12 && p[0]>p[1]);
 auto reordered=parse_strict(R"({"criteria":{"x":"X","y":"Y"},"instructions":"elige","type":"choice"})");assert(question_identity(r.questions[1].input)==question_identity(reordered));
 auto different_order=parse_strict(R"({"type":"choice","instructions":"elige","criteria":{"y":"Y","x":"X"}})");assert(question_identity(r.questions[1].input)!=question_identity(different_order));
 bool caught=false;try{parse_strict(R"({"x":1,"x":2})");}catch(const Error&){caught=true;}assert(caught);
 caught=false;try{answer(r.questions[1],{.2,.2});}catch(const Error&){caught=true;}assert(caught);
 caught=false;try{validate(parse_strict(R"({"state":"s","questions":{"x":{"type":"score","instructions":"q","criteria":["uno"]}}})"));}catch(const Error&){caught=true;}assert(caught);
 json fixture={{"model","myslm-1.5b-q4"},{"answers",{{"a",n},{"b",c},{"c",z}}},{"usage",{{"input_tokens",0},{"output_tokens",0}}}};std::cout<<"system_one_core ok\nfixture="<<fixture.dump()<<"\n";
}
