import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import {evaluate, scenarios, requirements} from "../docs/evidence-demo.mjs";
const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8");
test("browser scenarios and requirements match the actual shipped matrix fixtures", () => {
  assert.deepEqual(scenarios.complete, JSON.parse(read("examples/matrix-demo/pass/matrix.json")).cases);
  assert.deepEqual(scenarios.skipped, JSON.parse(read("examples/matrix-demo/fail/matrix.json")).cases);
  const policy = JSON.parse(read("examples/matrix-demo/policy.json"));
  assert.deepEqual(requirements, policy.requirements.map(r => r.id));
  for(const r of policy.requirements) {
    assert.equal(r.type,"json_pointer_equals");
    assert.equal(r.path,"matrix.json");
    assert.equal(r.pointer,"/cases/" + r.id);
    assert.equal(r.expected,"passed");
  }
  assert.equal(evaluate("complete").passed,true);
  assert.equal(evaluate("skipped").passed,false);
  assert.deepEqual(evaluate("skipped").results.filter(r=>!r.passed).map(r=>r.id),["repair"]);
  assert.throws(()=>evaluate("toString"));
});
test("demo has no submission channel and homepage links to it", () => {
  const html=read("docs/evidence-demo.html");
  assert.ok(html.includes("connect-src 'none'"));
  assert.ok(html.includes("form-action 'none'"));
  assert.ok(html.includes("this is not the full Buyer Gate"));
  assert.ok(html.includes("does not verify actual execution"));
  assert.ok(!/<(?:form|input|textarea)\b/i.test(html));
  assert.ok(read("docs/index.html").includes('href="./evidence-demo.html"'));
});
