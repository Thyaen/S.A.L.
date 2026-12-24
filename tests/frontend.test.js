import test from "node:test";
import assert from "node:assert/strict";
import {SAMPLE,tokenize,chunkText,retrieve,demoAnswer,buildQuiz} from "../dist/data.js";
test("chunking preserves content",()=>{assert.equal(chunkText("First paragraph.\n\nSecond paragraph.").length,2);assert.equal(chunkText("   ").length,0)});
test("supervised learning ranks relevant notes",()=>{assert.equal(retrieve("What is supervised learning?",[SAMPLE])[0].id,"ml-2")});
test("unsupported questions abstain",()=>{let response=demoAnswer("Quantum chromodynamics",[SAMPLE]);assert.equal(response.sources.length,0);assert.match(response.answer,/couldn't find/)});
test("source-grounded answer returns matching citations",()=>{let response=demoAnswer("Explain overfitting",[SAMPLE]);assert.equal(response.sources[0].id,"ml-5");assert.match(response.answer,/\[1\]/)});
test("curated quiz has valid answers",()=>{let q=buildQuiz([SAMPLE],SAMPLE.id,5);assert.equal(q.length,5);assert.ok(q.every(x=>x.options[x.answer]&&x.source))});
test("uploaded material quiz uses source passage",()=>{let d={id:"new",name:"Biology",chunks:[{id:"b1",label:"Cells",text:"Photosynthesis is the process through which plants convert sunlight into chemical energy. Chlorophyll absorbs light and helps plants produce glucose from carbon dioxide and water."}]};let qs=buildQuiz([d],"new",3);assert.ok(qs.length>0);assert.equal(qs[0].source,"b1");assert.ok(qs[0].q.includes("_____"))});
