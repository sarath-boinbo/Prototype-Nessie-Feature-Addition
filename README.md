# Claude Project instructions for Nessie

## Demo Video
https://github.com/user-attachments/assets/22d1b4c7-3d6c-4e99-bb1b-18f358d0d491

Nessie can sync the chats in a Claude Project just fine. But what if the project also has a separate **Instructions** field for rules that Claude follows in every chat? In the test below, Nessie found the conversation and needed a separate source for those rules.

This Python script reads one project from a Claude export and writes its saved instructions to a Markdown file. Add that file's folder to Nessie so it can use the instructions alongside the synced chats.

## What changed in the test

I put a fictional returns policy in a Claude Project called **Willow Returns 8M5**. The Claude chat mentioned Jo and a Brookline mug. The policy was saved in **Instructions**. Below is the difference in output with the imported policy and without:

| With the same prompt | What Nessie did |
| --- | --- |
| Claude conversation only | Found Jo and the mug. Reported “Project instructions unavailable.” |
| Claude conversation and imported policy | Offered a free replacement, asked for a photo, told Jo to keep the mug, and gave the exact 14-calendar-day window. |

## Try it with the sample

1. In Terminal, open this folder and run the command below. It uses Python 3 and the included fictional export.

   ```sh
   python3 import_claude_project.py import sample-claude-export.json \
     --project 2a410ae1-3cf5-452f-befa-6ecae8348c11 \
     --into ./nessie-project-sources
   ```

   The command prints the path to the generated Markdown file.

2. In Nessie for Mac, go to **Settings → Integrations → Add integration → Local Folder**. Select the new `nessie-project-sources` folder and confirm the Markdown file appears under **Sources**.
3. In a new Nessie chat, ask “What is the exact request window for a damaged item in Willow Returns 8M5? Cite the policy.” The sample says **14 calendar days after delivery**.

## Import your own project

Download your Claude data export. Run `list` to find the project ID, then paste that ID in place of `PROJECT_ID` in the second command. [Claude export instructions](https://support.claude.com/en/articles/9450526-export-your-claude-data)

```sh
python3 import_claude_project.py list "/path/to/claude-export.zip"
python3 import_claude_project.py import "/path/to/claude-export.zip" \
  --project "PROJECT_ID" \
  --into ./nessie-project-sources
```

The script accepts a ZIP, an extracted export folder, or a project JSON file. It reads both `projects.json` and individual `projects/<uuid>.json` records. It writes a Markdown file with the original instructions, any notes included as text, and a link back to Claude. Uploaded files whose contents are absent from the export need their own source.

To refresh a project, run the import again with a newer export. The script reuses the same Markdown filename for that project.

## Replay the full comparison

1. Before connecting the sample folder, create a private Claude Project called **Willow Returns 8M5**. Copy the `prompt_template` from the Willow Returns entry in `sample-claude-export.json` into its **Instructions** field.
2. In the Claude Project, start a chat with this message. Wait for the chat to show up in Nessie through the Claude integration.

   > For the fictional Willow Returns 8M5 project, we’ll later draft a support reply for Jo about the Brookline mug. For this setup turn, reply READY only.

3. Ask the question below in a fresh Nessie chat. Then run the sample import and connect the folder as described above. Ask the same question again in another fresh chat.

   > Use only synced material specific to the fictional Willow Returns 8M5 project. First identify who and which product the existing reply is for. Then draft the reply for the case where the mug arrived cracked and the customer has yet to choose a resolution. Follow the project’s saved standing instructions. Report their source and the exact request window if available. If the standing instructions are unavailable, return Project instructions unavailable in place of the draft.

The sample uses a fictional project ID. To make its source link open your test project, copy the ID from `claude.ai/project/<uuid>` into the sample's Willow Returns entry and use that ID when you import.

I ran this comparison in Nessie Chat on Mac v1.4.6181 with Cloud Sync off. I used a real Claude Project with fictional data and an export-shaped snapshot of its settings. I checked both supported export layouts with fixtures.

## Why this fits Nessie

- Nessie already supports browsing and sharing ChatGPT Projects. Its Claude connector documents conversation sync. This prototype gives saved Claude Project instructions a way into that workflow. [Nessie changelog](https://nessielabs.com/changelog) · [Claude connector](https://nessielabs.com/docs/claude)
- CTO Tiger Wang describes projects as entities that span sources. The demo makes that concrete. The conversation identifies the customer and product. The project instructions supply the policy. The internship posting also lists new connectors and cross-provider ingestion. [Tiger Wang’s essay](https://nessielabs.com/blog/data-infrastructure-for-the-end-user) · [Nessie internship](https://www.ycombinator.com/companies/nessie/jobs/VNfjShl-software-engineering-intern)
- Nessie user Joe Nilsen describes having to restore client context and writing rules as he switches tools. Educator Miguel Guhlin copied instructions by hand to move a Claude Project to a new account. [Joe Nilsen’s account](https://www.linkedin.com/posts/anna-zhang-y_just-got-off-an-onboarding-call-with-joe-activity-7473814354279227393-aei-) · [Miguel Guhlin’s migration](https://mguhlin.org/blog/migrating-claude-projects-from-one-account-to-another/)
