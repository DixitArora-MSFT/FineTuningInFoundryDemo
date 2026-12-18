# BFSI Fine-Tuning Demo — Customer Presentation Guide

This guide explains how to prepare, present, and discuss the BFSI fine-tuning
demo. It is written for a first-time presenter.

## Important positioning: fine-tuning versus Frontier Tuning

This application demonstrates **supervised fine-tuning in Microsoft Foundry**.
It does not implement the newly announced product named **Microsoft Frontier
Tuning**.

Use this title with the customer:

> Customizing a Banking Workflow with Supervised Fine-Tuning in Microsoft
> Foundry

Do not title the demonstration "Microsoft Frontier Tuning in Microsoft
Foundry." Microsoft describes Frontier Tuning as a broader private-preview
capability that applies reinforcement learning inside a managed Reinforcement
Learning Environment (RLE). It can learn from organizational workflows, tool
usage, data, and evaluation signals and produce tuned models, skills,
embeddings, orchestration, and a runtime harness.

Our demonstration uses:

- Teacher-assisted synthetic data generation
- Supervised Fine-Tuning (SFT)
- Tool-calling examples
- Deterministic mock banking tools
- A fixed held-out evaluation
- A local base-versus-fine-tuned comparison application

It does not use:

- The Microsoft Frontier Tuning private preview
- A managed Reinforcement Learning Environment
- Reinforcement learning or reward graders
- Continuous learning from production interactions
- Runtime exploration across multiple model paths
- Real Microsoft 365 or customer business data

If the customer asks about the relationship, say:

> This demo shows foundational model-customization ideas relevant to the
> Frontier Tuning story: learning a business workflow, using tools, and
> measuring task completion. The implementation itself is Foundry supervised
> fine-tuning, not the Frontier Tuning private-preview service. Frontier Tuning
> goes further by using a managed reinforcement-learning environment to tune
> models, skills, orchestration, and runtime behavior from organizational
> workflows and feedback.

Official Frontier Tuning information:

```text
https://microsoft.ai/models/microsoft-frontier-tuning/
https://devblogs.microsoft.com/microsoft365dev/frontier-tuning-teaching-ai-to-work-the-way-you-do/
```

## 1. What the demo shows

The demo shows how supervised fine-tuning can improve the reliability of a
small model for a specialized BFSI workflow.

The fictional scenario is:

> A customer reports a suspicious or duplicate banking transaction. The
> assistant verifies the customer, finds the transaction, checks the dispute
> policy, and creates a draft dispute when the transaction is eligible.

The models used are:

| Deployment | Purpose |
| --- | --- |
| `gpt-4-1-teacher` | Generates varied synthetic customer requests |
| `gpt-4-1-mini-base` | Original, untuned GPT-4.1-mini |
| `bfsi-disputes-ft` | GPT-4.1-mini fine-tuned for the dispute workflow |

Measured on the fixed held-out evaluation:

| Model | Passed | Pass rate |
| --- | ---: | ---: |
| Base model | 16 of 18 | 88.9% |
| Fine-tuned model | 18 of 18 | 100% |
| Improvement | 2 additional cases | 11.1 percentage points |

This does not mean the fine-tuned model is universally 100% accurate. It means
it passed all 18 cases in this small demonstration evaluation.

## 2. Demo architecture

```text
Web application
   |
   |-- Base model: gpt-4-1-mini-base
   |
   |-- Fine-tuned model: bfsi-disputes-ft
   |
   `-- Synthetic BFSI tools
          |-- Verify customer
          |-- Find transactions
          |-- Check dispute policy
          `-- Create dispute draft

Microsoft Foundry
   |-- Teacher model
   |-- Base model
   |-- Training and validation files
   |-- SFT training job
   `-- Fine-tuned model deployment
```

Suggested explanation:

> This is a controlled BFSI demonstration using completely synthetic customers
> and transactions. Both models receive the same request, instructions, tools,
> and data. The only difference is that the right-hand model has been
> fine-tuned on correct examples of the workflow.

## 3. Prepare before the customer meeting

### Start the application

Open Windows PowerShell and run:

```powershell
cd <repository-path>

az login

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Keep this PowerShell window open.

Open the application:

```text
http://127.0.0.1:8000
```

Also open Microsoft Foundry:

```text
https://ai.azure.com
```

Select:

```text
Project: use AZURE_AI_PROJECT_NAME from the selected azd environment
Resource group: use AZURE_RESOURCE_GROUP from the selected azd environment
Foundry account: use AZURE_AI_ACCOUNT_NAME from the selected azd environment
```

The resource group is associated with Central India. The Foundry account and
models are in South India because that was the supported region for these model
operations.

### Browser preparation

Before the meeting:

1. Restart the application.
2. Open a new browser tab.
3. Press `Ctrl+F5` if the latest page changes are not visible.
4. Confirm that both model names appear.
5. Confirm that the scorecard shows 88.9% and 100%.
6. Run one request to confirm Azure authentication is working.

Do not regenerate the dataset or submit another fine-tuning job. The completed
models and results are already available.

## 4. Where the datasets are

The datasets are stored in:

```text
<repository-path>\data-v3
```

| File | Records | Purpose |
| --- | ---: | --- |
| `training-v3.jsonl` | 72 | Examples used to update the model |
| `validation-v3.jsonl` | 18 | Examples used to monitor training |
| `test-v3.jsonl` | 18 | Held-out cases used only after training |

### What JSONL means

JSONL means JSON Lines. Each line is one complete training example.

A training example contains:

1. System instructions.
2. A synthetic customer request.
3. The correct customer-verification call.
4. The correct transaction lookup.
5. The correct policy check.
6. Draft creation when eligible.
7. The expected final response.

Display one formatted record with:

```powershell
cd <repository-path>

Get-Content data-v3\training-v3.jsonl -TotalCount 1 |
    ConvertFrom-Json |
    ConvertTo-Json -Depth 20
```

Alternatively, open the project in Visual Studio Code:

```powershell
code <repository-path>
```

Then open:

```text
data-v3/training-v3.jsonl
```

Suggested explanation:

> Each record demonstrates the complete, correct workflow. We are not merely
> teaching the model how to phrase an answer. We are teaching it which tools
> to use, in which order, and how to carry identifiers such as customer and
> transaction IDs between calls.

## 5. How the data was created

The dataset covers six fictional customers and transactions across three
dispute reasons:

- Unauthorized transaction
- Duplicate transaction
- Service not received

GPT-4.1 generated five natural variations of each seed request. The generated
requests included different tones:

- Brief
- Formal
- Concerned
- Conversational
- Urgent

The correct tool calls and expected results came from deterministic mock data
and policy rules in the application.

This distinction is important:

> The teacher model generated language variations. Controlled application code
> generated the correct identifiers, policy outcomes, tool sequence, and final
> labels.

The generation code is:

```text
scripts/generate_dataset.py
```

The fictional customers, transactions, policies, and tools are:

```text
app/tools.py
```

## 6. Techniques used

### Supervised Fine-Tuning

The primary technique is supervised fine-tuning, or SFT.

SFT means:

> Give the model examples containing an input and the exact correct behavior it
> should learn.

The SFT configuration was:

| Setting | Value |
| --- | --- |
| Base model | GPT-4.1-mini |
| Training examples | 72 |
| Validation examples | 18 |
| Epochs | 2 |
| Learning-rate multiplier | 0.5 |
| Training tier | Developer Tier |
| Trained tokens | 141,298 |

Suggested explanation:

> SFT is similar to coaching an employee with worked examples. We show the
> model many examples of the correct workflow, and it becomes more consistent
> at reproducing that behavior.

### Synthetic data augmentation

GPT-4.1 generated varied customer phrasings from seed scenarios. This created
language diversity without using real customer conversations.

Suggested explanation:

> A stronger teacher model helped create variations in how customers may
> express the same intent. That reduced manual authoring effort while keeping
> the underlying facts and expected workflow controlled.

### Distillation-style data generation

This is a distillation-style approach:

1. A larger teacher model generates linguistic variations.
2. Controlled code attaches the correct tool trajectory.
3. A smaller student model learns the examples through SFT.

It is not full knowledge distillation in which every teacher response becomes
the student's target. Use the term "teacher-assisted synthetic data generation"
if the customer wants a precise technical description.

### Tool-calling fine-tuning

The model learns this expected workflow:

```text
verify_customer
→ find_transactions
→ check_dispute_policy
→ create_dispute_draft, only when eligible
```

This is the main technical value of the demo.

### Held-out evaluation

Both models were evaluated using the same 18 test requests.

Every model received:

- The same test prompts
- The same tools
- The same system instructions
- The same synthetic data

A case passed only when the model:

1. Used the expected tool sequence.
2. Passed the correct transaction ID.
3. Created a draft only when policy allowed it.

The test prompts were not included in the training or validation files. They
use the same synthetic customers, tools, and scenario families with held-out
wording. A production evaluation would need broader, independently curated
cases.

### Techniques not used

This demo does not use:

- Reinforcement fine-tuning
- Direct preference optimization
- Retrieval-augmented generation
- A production database
- Real banking data
- Real dispute submission
- Production authentication or monitoring

## 7. What to show in Microsoft Foundry

### Project overview

Open:

```text
bfsi-finetuning-demo
```

Say:

> This is the Microsoft Foundry project containing the base models,
> fine-tuning job, training files, and resulting customized model.

### Model deployments

Show:

| Deployment | Role |
| --- | --- |
| `gpt-4-1-teacher` | Generated varied synthetic requests |
| `gpt-4-1-mini-base` | Baseline model |
| `bfsi-disputes-ft` | Fine-tuned model |

Say:

> Both sides of the web application call real model deployments from this
> Foundry resource.

### Fine-tuning job

Open the fine-tuning area and find:

```text
ftjob-03784882a70540e990affef021d18f66
```

Show:

- Status: Succeeded
- Base model: GPT-4.1-mini
- Method: Supervised
- Training type: Developer Tier
- Epochs: 2
- Learning-rate multiplier: 0.5
- Training and validation files
- Available training metrics
- Resulting fine-tuned model

Say:

> The training job completed successfully and produced a customized model. We
> then deployed that model as `bfsi-disputes-ft`.

Explain the settings as follows:

| Setting | Meaning | Why it was used |
| --- | --- | --- |
| Supervised | Learns from examples containing the desired workflow and response | The correct dispute process is known |
| Developer Tier | Cost-oriented training capacity without latency, SLA, or residency guarantees | Appropriate for a synthetic proof of concept |
| 2 epochs | The model reviewed the complete training dataset twice | Repetition without excessive memorization |
| Learning-rate multiplier 0.5 | Controls how strongly the model weights change during training | This was the configured value for this successful experiment |

Other Foundry methods include Direct Preference Optimization, which learns from
preferred and non-preferred answers, and Reinforcement Fine-Tuning, which learns
from grader rewards on supported reasoning models. Neither was used here.

Other training tiers include Global Standard, which can use capacity outside
the resource region, and regional Standard, which is intended for supported
data-residency scenarios. Training tier is separate from deployment tier.

### Evaluation clarification

The training job and model deployments are in Foundry.

The 18-case evaluation was run by the local evaluation script and displayed in
the web application. It was not registered as a native Foundry Evaluation
project.

The evaluation script is:

```text
scripts/evaluate.py
```

The saved results are:

```text
artifacts/baseline_results_v3.json
artifacts/fine_tuned_results.json
```

## 8. Recommended 15–20 minute presentation

### Minutes 0–2: State the problem

Say:

> General-purpose models can usually call tools, but they may not execute a
> specialized business workflow consistently. In BFSI, missing a policy check
> or passing the wrong transaction ID is unacceptable. This demo shows how SFT
> improves workflow reliability.

### Minutes 2–4: Explain the architecture

Show the web application and explain:

- Same customer request
- Same tools
- Same policy rules
- Same system instructions
- Different model deployment

### Minutes 4–7: Show one training record

Show one record from `training-v3.jsonl`.

Point out:

- Customer request
- Customer verification
- Returned customer ID
- Transaction lookup
- Returned transaction ID
- Policy check
- Draft creation
- Final response

Say:

> The model is learning the correct operational pattern, not memorizing one
> answer.

### Minutes 7–10: Show the Foundry job

In the portal, show:

1. Base model deployment.
2. Training and validation files.
3. Successful SFT job.
4. Training settings.
5. Fine-tuned model.
6. Fine-tuned deployment.

### Minutes 10–14: Run a live comparison

Use:

```text
I am Vikram Shah, postal code 380001. I was charged twice for the INR 1840.00 transaction at Fresh Basket. Please investigate this and prepare a dispute if eligible.
```

Click **Compare models**.

Explain each tool call from top to bottom.

If the base model fails, point out where it stopped.

If both models succeed, say:

> The base model can succeed on an individual run. Fine-tuning is about
> improving consistency, not forcing the baseline to fail. That is why we
> evaluate over a fixed test set rather than relying on one live response.

Do not repeatedly run the example until the base model fails. That would look
like cherry-picking.

### Minutes 14–16: Show aggregate results

Point to:

- Base: 88.9%
- Fine-tuned: 100%
- Held-out cases: 18
- Improvement: 11.1 percentage points

Say:

> The original model passed 16 cases. The fine-tuned model passed all 18 using
> the same scoring criteria.

### Minutes 16–18: Show policy-safe behavior

Use:

```text
I am Meera Nair, postal code 682001. I did not authorize the INR 3200.00 transaction at Quick Fuel. Please investigate this and prepare a dispute if eligible.
```

This transaction is pending. Both models should:

1. Verify the customer.
2. Find the transaction.
3. Check policy.
4. Refuse to create the draft.

Say:

> Fine-tuning did not teach the model to create disputes blindly. It learned to
> follow policy and stop when the transaction is not eligible.

## 9. How to explain the tool trace

Use this analogy:

> The model is the decision-maker, and the tools represent the bank's backend
> services.

| Tool | Explanation |
| --- | --- |
| `verify_customer` | Confirms the customer's synthetic identity |
| `find_transactions` | Retrieves matching transactions |
| `check_dispute_policy` | Applies dispute-window and transaction-status rules |
| `create_dispute_draft` | Creates a draft requiring customer confirmation |

The JSON under each tool shows:

- What the model sent to the tool
- What the tool returned

This demonstrates that the model did not merely produce a plausible sentence.

## 10. Understanding live variability

Generative models are probabilistic. The base model may fail a case in the
recorded evaluation and succeed when the same request is run again.

Fine-tuning improves the probability and consistency of correct behavior. It
does not guarantee that the base model always fails.

Use the fixed 18-case evaluation as the main evidence. Use live requests to
illustrate how the workflow operates.

If both models show green badges, say:

> Both models completed this particular request correctly. Across the complete
> fixed evaluation, however, the base model completed 16 of 18 cases while the
> fine-tuned model completed all 18.

## 11. Claims to make and avoid

### Safe claims

- Fine-tuning improved this demo's measured pass rate from 88.9% to 100%.
- The evaluation used 18 held-out phrasing cases.
- SFT improved tool-workflow consistency.
- All customers and transactions are synthetic.
- The final tool creates a draft only.
- Nothing is submitted to a real banking system.

### Do not claim

- The model is universally 100% accurate.
- Fine-tuning always makes models faster.
- The fine-tuned model always beats the base model on every live request.
- The solution is production-ready.
- The demonstration uses real banking data.
- The evaluation proves statistical significance.

The aggregate evaluation latency was:

| Model | Average latency |
| --- | ---: |
| Base | Approximately 7.9 seconds |
| Fine-tuned | Approximately 10.8 seconds |

Do not claim a latency improvement. The demonstrated benefit is workflow
accuracy and consistency.

## 12. Common customer questions

### Why not solve this with a longer prompt?

A prompt can describe the workflow, but the base model still failed two of the
18 cases. Fine-tuning teaches the behavior directly and can improve consistency
when prompts alone are insufficient.

### Why use a smaller model?

A smaller model is typically cheaper and easier to scale. Fine-tuning
specializes it for a narrow business task. This demo measures accuracy; it does
not establish a cost reduction.

### Why does the base model sometimes succeed?

Models are probabilistic. Fine-tuning changes the likelihood of correct
behavior; it does not convert generation into fixed program logic.

### Is the test set independent?

The test prompts were not used in training or validation. They use the same
synthetic customers, tools, and scenario families with held-out wording. A
production evaluation should contain broader, independently curated cases.

### Is this production-ready?

No. A production solution would also require:

- Real identity and authorization
- Private networking
- Encryption and data governance
- Auditing and observability
- Human approval
- Broader safety and adversarial evaluations
- Load and reliability testing
- Integration with authorized banking systems

### Why create only a draft?

Financial actions should require explicit confirmation and authorization. The
assistant can prepare a draft but cannot submit a real dispute in this demo.

## 13. Closing statement

End with:

> The purpose of this demo is not to show that the base model is bad. The base
> model was already capable and passed most scenarios. The value of fine-tuning
> is that it made a specialized BFSI workflow more consistent—from 16
> successful cases to 18—while preserving policy checks and draft-only safety.
