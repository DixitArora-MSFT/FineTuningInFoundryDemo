const runButton = document.querySelector("#run");
const status = document.querySelector("#status");

function evaluateWorkflow(result) {
  const policyStep = result.trace.find(step => step.tool === "check_dispute_policy");
  const draftStep = result.trace.find(step => step.tool === "create_dispute_draft");
  if (!policyStep) return {passed: false, label: "Incomplete: policy was not checked"};
  if (policyStep.result.eligible && !draftStep) {
    return {passed: false, label: "Incomplete: eligible dispute draft was not created"};
  }
  if (!policyStep.result.eligible && draftStep) {
    return {passed: false, label: "Incorrect: ineligible dispute draft was created"};
  }
  return {passed: true, label: "Workflow completed correctly"};
}

function renderResult(targetId, result) {
  const target = document.querySelector(targetId);
  target.replaceChildren();
  if (!result) {
    target.className = "output empty";
    target.textContent = "Fine-tuned deployment is not connected yet.";
    return;
  }
  target.className = "output";
  const outcome = evaluateWorkflow(result);
  const outcomeBadge = document.createElement("p");
  outcomeBadge.className = `outcome ${outcome.passed ? "pass" : "fail"}`;
  outcomeBadge.textContent = outcome.label;
  target.append(outcomeBadge);

  const answer = document.createElement("p");
  answer.className = "answer";
  answer.textContent = result.answer;
  target.append(answer);

  const heading = document.createElement("h3");
  heading.textContent = "Tool trace";
  target.append(heading);

  const trace = document.createElement("ol");
  if (!result.trace.length) {
    const item = document.createElement("li");
    item.textContent = "No tools called";
    trace.append(item);
  }
  result.trace.forEach((step, index) => {
    const item = document.createElement("li");
    const name = document.createElement("strong");
    name.textContent = step.tool;
    const args = document.createElement("code");
    args.textContent = JSON.stringify(step.arguments);
    const toolResult = document.createElement("small");
    toolResult.textContent = JSON.stringify(step.result);
    item.append(name, args, toolResult);
    trace.append(item);
  });
  target.append(trace);

  const metrics = document.createElement("div");
  metrics.className = "metrics";
  [`${result.latency_ms} ms`, `${result.prompt_tokens} prompt tokens`, `${result.completion_tokens} completion tokens`]
    .forEach(value => {
      const metric = document.createElement("span");
      metric.textContent = value;
      metrics.append(metric);
    });
  target.append(metrics);
}

async function loadConfig() {
  const config = await fetch("/api/config").then(response => response.json());
  document.querySelector("#base-model").textContent = config.base_model;
  document.querySelector("#ft-model").textContent = config.fine_tuned_model || "pending";
  const metrics = await fetch("/api/metrics").then(response => response.json());
  if (metrics.base && metrics.fine_tuned) {
    const baseRate = metrics.base.pass_rate * 100;
    const tunedRate = metrics.fine_tuned.pass_rate * 100;
    document.querySelector("#base-rate").textContent = `${baseRate.toFixed(1)}%`;
    document.querySelector("#ft-rate").textContent = `${tunedRate.toFixed(1)}%`;
    document.querySelector("#case-count").textContent = metrics.base.cases;
    document.querySelector("#improvement").textContent = `+${(tunedRate - baseRate).toFixed(1)} pts`;
  }
}

runButton.addEventListener("click", async () => {
  runButton.disabled = true;
  status.textContent = "Running the same request against both models...";
  try {
    const response = await fetch("/api/compare", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message: document.querySelector("#message").value}),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Comparison failed");
    renderResult("#base-output", payload.base);
    renderResult("#ft-output", payload.fine_tuned);
    status.textContent = "Comparison complete";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    runButton.disabled = false;
  }
});

loadConfig();
