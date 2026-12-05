# How these labels were made

- **Sheet:** `index.html`, 20 panel conversations (shown with the policy and full conversation; no labels).
- **Answers (`answers.csv`):** drafted by an AI model from the sheet, then reviewed item by item by Edward Thng,
  who kept or changed each answer. Which model drafted them, and whether it could see `answer_key.json`,
  was not recorded.
- **So:** this is a model-drafted, human-reviewed check, not an independent blind human labelling.
  Reviewing a model's draft can anchor the reviewer toward it.
- **Score:** `python3 src/auditgap/human_check.py --score docs/human_check` compares the answers with the
  database labels in `answer_key.json`.
