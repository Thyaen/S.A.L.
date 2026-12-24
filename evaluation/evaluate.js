import {readFileSync} from "node:fs";
import {SAMPLE,retrieve} from "../dist/data.js";
const cases=JSON.parse(readFileSync(new URL("./cases.json",import.meta.url),"utf8"));
let correct=0;
for(const {question,expected} of cases){const actual=retrieve(question,[SAMPLE],1)[0]?.id??null;const pass=actual===expected;correct+=Number(pass);console.log(pass?"PASS":"MISS",question,"Expected:",expected,"Actual:",actual)}
console.log("Top-1/abstention match:",correct+"/"+cases.length,Math.round(correct/cases.length*100)+"%");
