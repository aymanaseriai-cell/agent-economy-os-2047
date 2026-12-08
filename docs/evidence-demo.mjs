// Deliberately narrow demonstration: fixed synthetic fixtures, no network or input.
export const requirements = Object.freeze(["edit", "reconstruct", "repair"]);
export const scenarios = Object.freeze({
  complete: Object.freeze({edit:"passed",reconstruct:"passed",repair:"passed"}),
  skipped: Object.freeze({edit:"passed",reconstruct:"passed",repair:"skipped"})
});
export function evaluate(name) {
  if (!Object.hasOwn(scenarios, name)) throw new Error("Unknown synthetic scenario");
  const values = scenarios[name];
  const results = requirements.map(id => ({id, value:values[id], passed:values[id] === "passed"}));
  return {results, passed:results.every(r => r.passed)};
}
if (typeof document !== "undefined") {
  const tbody = document.getElementById("results");
  const summary = document.getElementById("summary");
  const buttons = Object.keys(scenarios).map(id => document.getElementById(id));
  function render(name) {
    const report = evaluate(name);
    tbody.replaceChildren(...report.results.map(result => {
      const tr = document.createElement("tr");
      for (const value of [result.id, result.value, result.passed ? "PASS" : "FAIL"]) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      }
      tr.lastElementChild.className = result.passed ? "pass" : "fail";
      return tr;
    }));
    summary.textContent = report.passed ? "PASS — three declared checks satisfied." : "FAIL — a required case was skipped.";
    summary.className = report.passed ? "pass" : "fail";
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.id === name));
  }
  for (const button of buttons) button.addEventListener("click", () => render(button.id));
  render("complete");
}
