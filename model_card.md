# PawPal+ Model Card

## 1. Limitations and Biases

**What are the limitations or biases in this system?**

The scheduler does not optimize the day: it keeps the owner-entered times, sorts tasks chronologically, and attaches priority ranks without using them to select or reorder tasks. It can report availability and duration-overlap warnings, but it does not resolve them. In the UI, the displayed conflict warning only catches identical start times, and availability warnings are not shown as their own alert. The app also supports one active pet at a time and has no persistent storage.

The Gemini explanation can still be wrong or make unsupported claims, even though its instructions limit it to the supplied plan and prohibit medical urgency advice. Priorities and task descriptions come from the owner, so any assumptions in that input carry through the plan. There is no separate dataset or evaluation for measuring bias in generated explanations.

## 2. Potential Misuse

**Could the AI be misused, and how would you prevent that?**

An owner could mistake the explanation for a revised schedule or for veterinary advice, especially when a task description mentions medication or symptoms. The app keeps the scheduler’s plan separate: Gemini returns text only, and the text is not applied to tasks, priorities, or times. Its prompt also says not to make scheduling decisions or medical urgency recommendations.

Those guardrails are not a guarantee that every generated response will follow them. I would treat the explanation as something for the owner to check against the displayed plan, not as a substitute for the schedule or advice from a veterinarian.

## 3. Reliability Testing

**What surprised you while testing the system's reliability?**

I was surprised that the SDK error already contained useful status and message fields, but the original wrapper hid them behind one generic error. Mock tests let me check that the HTTP status and API status are surfaced while the configured key is redacted. I also found that the original `gemini-2.5-flash` model was deprecated in the current model documentation, so the integration was moved to `gemini-3.5-flash-lite`.

The full pytest suite passed with 43 tests. Gemini behavior in pytest is mocked; separately, one minimal live request with the prompt `Reply with OK only.` returned nonempty text. That was only a model smoke check, not a live explanation of a real daily plan.

## 4. AI Collaboration

**Describe how AI tools helped build this project. Identify one suggestion accepted and one suggestion rejected or revised, explaining why.**

I used AI coding assistance to inspect the Gemini SDK error fields, wire the explainer into Streamlit, and add tests for the button flow and API error handling. I accepted the suggestion to pass the scheduler’s structured plan to Gemini only after an explicit button click; that keeps the scheduler responsible for times and priorities and avoids sending requests on ordinary page reruns.

I did not accept a suggestion to turn scheduling conflicts into hard errors. I kept them as warnings, as documented in the existing project reflection, because the owner should still be able to view a plan and its conflicts. I verified the warning behavior with the scheduler tests rather than treating an AI suggestion as a requirement.
