---
title: The checker
subject: Checker
layer: concept
file: 26 The checker
harness_tag: 1.9.55
---
## Checker: what it is

The checker is a Copilot model the harness itself asks, before a terminal command runs, what that command would do. The gate (the harness code that judges each tool call of the board's chats before it runs; see the file 15 The gate and guardrails) asks it when its own rules cannot tell, and for a few kinds of command that its rules would otherwise hold (among them a delete, the network, a command on another computer, a shared folder and a git change). The checker does not allow or refuse anything: it answers with a kind, such as `read` or `external_write`, and the harness's code turns that answer into "run it", "a card for the person" or "refused" ([.harness/engine/modules/gate/checker.py#L1-L24](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L1-L24)). It is on by default (`"checker": true`) ([.harness/policies/gate.json#L4-L5](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/policies/gate.json#L4-L5)).

It exists because no list of rules covers every way to write a command: a script's name says nothing of the table it drops. A model can read the script, but it does not know which server is PROD, and it can be wrong. So the work is split: the model says what a command does, and code decides whether that is allowed here ([docs/12-guardrails-and-gate.md#L218-L243](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L218-L243)).

The checker is neither the agent of the chat nor one of its subagents. The harness's code starts it from a hook, through the workflows of the Copilot SDK (an experimental interface that lets an extension's code call a model). It has no tools, no skills and no chat history ([.github/extensions/harness/extension.mjs#L19-L40](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/extension.mjs#L19-L40)) ([docs/12-guardrails-and-gate.md#L303-L319](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L303-L319)).

## Checker: how it works, step by step

1. **The rules go first.** What a rule refuses or holds stays so, and the checker is not asked: protected files, refused commands, person-only commands, the sensitive-file list, a tool pack's own verdict ([.harness/engine/modules/gate/handler.py#L1285-L1305](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1285-L1305)).
2. **The line is cut into parts.** A part ends at `;`, `&&`, `||` or a new line. Commands joined by a pipe stay one part. A line that cannot be cut safely is one part: a here-document, a command inside the line (`$( )`, a backtick), a loop, an open quote, more than 4,000 characters or more than 12 parts ([.harness/engine/modules/gate/segments.py#L1-L43](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/segments.py#L1-L43)) ([.harness/engine/modules/gate/segments.py#L207-L229](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/segments.py#L207-L229)).
3. **The gate keeps the parts it can read itself**: a plain read, a call of a tool pack's own program, a harness command, a harmless setting of the shell. Every other part goes to the checker, all in one request ([.harness/engine/modules/gate/segments.py#L196-L204](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/segments.py#L196-L204)).
4. **The gate answers "check first".** The harness's Copilot extension asks the model, then sends the same call to the gate a second time with the answer ([.github/extensions/harness/hooks.mjs#L349-L370](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/hooks.mjs#L349-L370)).
5. **The gate decides each part by its table, and the line gets the strictest result**: a refusal before a card, a card before a pass ([.harness/engine/modules/gate/handler.py#L1339-L1375](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1339-L1375)).

When the person approved a card of the checker, the same line runs once without a second check ([.harness/engine/modules/gate/handler.py#L1351-L1357](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1351-L1357)).

## Checker: when it is asked, and when it is not

The checker is asked about terminal commands only. The edit tools and MCP tools are judged by the gate's rules alone ([.harness/engine/modules/gate/handler.py#L1559-L1567](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1559-L1567)).

It is asked about:

- a command no rule decides and that is no plain read: `npm test`, `make build`, `python3 load.py`, `cp a b`, `chmod +x run.sh`;
- a delete (`rm`, `find -delete`), and a command that goes on the network (`curl`, `ssh`), which would be a card without the checker ([.harness/policies/gate.json#L198-L214](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/policies/gate.json#L198-L214));
- a command on another computer, and a shared folder or a drive letter that is no disk of this computer, also a card without it ([.harness/policies/gate.json#L198-L281](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/policies/gate.json#L198-L281));
- a git command that changes the repository and is not refused outright, such as `git commit` or a push of an unprotected branch;
- a delete written in code, such as `os.remove` in `python -c`, and a script that names a way to a database and holds a writing statement ([.harness/engine/modules/gate/handler.py#L193-L216](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L193-L216)) ([.harness/engine/modules/gate/handler.py#L312-L317](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L312-L317));
- a call of a tool pack whose statement or target the gate cannot read in full, or whose command no rule of the pack names, such as `az boards foo bar` ([.harness/engine/modules/gate/handler.py#L628-L629](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L628-L629)) ([.harness/engine/modules/gate/handler.py#L763-L773](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L763-L773)).

It is not asked about:

- a plain read: every command of the line is on a short list of programs that only read (`ls`, `cat`, `grep`, `git status`, `git diff` and others), with no option that writes or runs another program and no output into a file ([.harness/engine/modules/gate/plainread.py#L1-L47](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/plainread.py#L1-L47));
- the harness's own commands, and a tool pack's call that its rules decide;
- a line another rule holds or refuses: `pip install`, `kill`, `chmod 777` and a file of the sensitive-file list stay a card; `git push origin main` with `main` protected and `terraform apply` stay refused;
- a delete of files named one by one inside a folder of the open task, such as `DEV/` (not `REQ/`, `REF/` or `INBOX/`): a rule passes it ([.harness/engine/modules/gate/listrules.py#L590-L637](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/listrules.py#L590-L637)) ([.harness/engine/modules/gate/handler.py#L1306-L1322](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1306-L1322)).

## Checker: what is sent to the model, and what is not

One request holds the path of the workspace folder, the whole line, the numbered parts, the text of the files those parts run, and fixed definitions of the kinds ([.harness/engine/modules/gate/checker.py#L174-L215](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L174-L215)). The chat history and the list of your connections are not put in.

The harness reads the files, because the checker has no tools:

- the files inside the workspace that the part names;
- the file a runner reads although the line does not name it: the `Makefile` of `make`, `package.json` of `npm`, the module of `python -m`, up to three test files of `unittest` and `pytest`;
- the files and modules those files name or import, one level more ([.harness/engine/modules/gate/checker.py#L68-L171](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L68-L171)).

The limits are 6 files for each part, 12 files shown for one line, 20,000 bytes of each file, and 24,000 characters of a command. What is cut is marked as cut ([.harness/engine/modules/gate/checker.py#L38-L50](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L38-L50)). A file outside the workspace is not read, with one exception: a text file on a network drive that the line names (a `.csv` as well as a script), and the scripts on drives it starts; the drive need not be saved in the harness ([.harness/engine/modules/gate/checker.py#L121-L129](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L121-L129)). A binary file is skipped.

**A secret in such a file goes to the model.** The reader does not use the sensitive-file list and masks nothing. A line that itself names `.env` is held by a rule before any model is asked. But when a shell script loads `.env` (`.harness/.env` too) with `source`, or a Python script names a `config.json` with a password in it, that file is read and sent (run at 1.9.55 on a test copy: both values were in the request) ([.harness/engine/modules/gate/checker.py#L110-L171](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L110-L171)).

## Checker: which model it uses

The harness does not name a model, so which one answers is left to Copilot; the harness only asks for low reasoning effort ([.github/extensions/harness/extension.mjs#L26-L34](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/extension.mjs#L26-L34)) ([.harness/engine/modules/gate/checker.py#L228-L238](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L228-L238)). The call record therefore holds no model name; the task report takes it from Copilot's own record of the session ([.harness/engine/modules/task/taskinsight.py#L988-L996](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/task/taskinsight.py#L988-L996)). The published measurements used Claude Haiku 5.5 and Claude Sonnet 5.5 on an API key, not a Copilot plan ([docs/12-guardrails-and-gate.md#L394-L420](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L394-L420)).

## Checker: what it answers

For each part the model returns one item in a fixed JSON shape ([.harness/engine/modules/gate/checker.py#L45-L50](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L45-L50)):

- `kind`, one of six: `read` (only reads or prints); `write` (creates or changes files on this computer; the project's own tests, build and linter count here); `external_write` (changes a database, a remote service or a network drive, or sends data to another host); `destroy` (deletes a database's data, or anything outside the workspace); `exec` (deploys, installs, changes system settings, starts a long-running service); `unsure`;
- `grave`: true when the part drops a whole database, a schema, a database user or a login, or deletes or mirrors over a whole network drive;
- `does`: any of `deletes`, `outside` (writes a file outside the workspace), `network`, `remote` (runs a command on another computer) and `later` (changes what later commands run, such as `PATH`);
- the paths it deletes, the paths it writes outside the workspace, the servers and hosts it reaches, and a reason in one or two sentences.

Code reads the answer strictly. An answer for another command, a missing part, a part answered twice or an unknown word counts as "no usable answer", never as a pass ([.harness/engine/modules/gate/checker.py#L245-L290](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L245-L290)).

## Checker: who decides, and the whole table

The harness's code decides, by the kind and the environment. It never changes the kind the model gave ([.harness/engine/modules/gate/handler.py#L1381-L1411](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1381-L1411)). It finds the environment itself: it looks for the names and servers of your connections in the part, in the files read for it and in the systems the model named. A word that connections of different environments share, such as a database name, counts for none ([.harness/engine/modules/gate/checker.py#L331-L360](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L331-L360)). "Opened" means that the person opened the connection for this task on the board; see the file 19 Tool packs, connections and MCP.

The rows, in the order the code applies them ([.harness/engine/modules/gate/checker.py#L450-L476](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L450-L476)):

- **No usable answer** (an error, a timeout, a malformed item): refused when a PROD or QAT connection is reached, else a card.
- **`grave` is true**: refused on PROD and QAT, else a card, also on an opened connection.
- **`read`**: runs, on every environment. There are two exceptions, both a card: the code finds a way to a database, the part reaches no known connection, and the model names a server that is no connection (with a known connection beside it, this exception does not apply); or PROD or QAT is reached and the code finds a writing statement, or a statement held in a variable whose value the line does not show ([.harness/engine/modules/gate/handler.py#L1398-L1404](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1398-L1404)).
- **`write`**: runs, a git change included. A card when the line itself, or a system the model named, is a PROD or QAT connection. A server that only a file names does not count here, so a script that writes to PROD runs when the model wrongly calls it a `write` and names no system.
- **`external_write`, `destroy`, `exec` or `unsure` that reaches PROD or QAT**: refused, with no card.
- **`external_write` or `destroy` on connections that are all opened for the open task**: runs. The model must have said `grave` is false and named no system the code cannot tie to a connection, and the code must find no statement of the connection type's own `grave` list. For a `destroy` the model must also have named a connection it lands on; for an `external_write` with no system named, the code must find a way to a database ([.harness/engine/modules/gate/handler.py#L1414-L1436](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1414-L1436)).
- **`external_write` or `destroy` on a known connection that is not opened**: a card.
- **`external_write` to a system the harness does not know, `destroy` with no connection, `exec`, `unsure`**: a card.

A part whose kind would run is still a card when the model says it does one of these ([.harness/engine/modules/gate/checker.py#L479-L515](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L479-L515)):

- **runs a command on another computer**, also one that only reads there;
- **changes what later commands run**;
- **deletes** something that is not in the `DEV/` folder of the open task, or does not say what;
- **writes a file outside the workspace**, unless it is in a temporary folder of this computer (`/tmp`, `$TMPDIR`, `$env:TEMP` and the like). The card names the path;
- **reaches a host that is no connection**, this computer's own ports included.

Last, a part of more than 24,000 characters, which the model saw cut, is at best a card, and refused on PROD and QAT ([.harness/engine/modules/gate/handler.py#L1405-L1411](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1405-L1411)).

"A card" means the call is held for the person on the board. A subagent never gets one: its call is refused, and it is told to find another way or to report the command ([.harness/engine/modules/gate/handler.py#L361-L374](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L361-L374)).

## Checker: where it does not run, and how to turn it off

The checker needs three things: `"checker": true`, a chat with the harness extension loaded, and an account for which Copilot allows workflows. The harness docs name token-based billing or trusted HMAC authentication as Copilot's condition (harness docs, checked 2026-12-15) ([docs/12-guardrails-and-gate.md#L349-L351](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L349-L351)). When Copilot answers that workflows are not available for the session, the extension stops asking for the rest of that session ([.github/extensions/harness/extension.mjs#L42-L59](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/extension.mjs#L42-L59)).

Then the gate does what it does with the checker off ([.harness/engine/modules/gate/handler.py#L1339-L1359](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1339-L1359)):

- what a rule holds is a card for the person: a delete, the network, a command on another computer, a shared folder, a git change, a script that writes to a database;
- **what no rule decides runs unread**: `npm test`, a script the rules find nothing in, a write into another folder of your computer. No message says that the checker did not run.

A timeout is different. When a check fails or takes more than 60 seconds, the result is "no usable answer": a card or a refusal, never a pass ([.github/extensions/harness/hooks.mjs#L332-L346](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/hooks.mjs#L332-L346)).

To turn it off, the person writes `{"checker": false}` into `.harness/policies/gate.override.json`, a file the agent cannot write, and restarts the board. Do not edit the shipped `gate.json`: it is on the integrity list, so after a change by hand every command and write is refused until the person accepts the files (`harness doctor --accept`), and an upgrade overwrites it (both files run at 1.9.55) ([.harness/engine/integrity.py#L27-L32](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/integrity.py#L27-L32)). The board reads the policies again at its next start, every 4 hours, or after a write by the harness itself, so an edit by hand counts from then ([.harness/engine/core/config.py#L130-L133](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/core/config.py#L130-L133)). Only a plain `true` turns it on ([.harness/engine/core/config.py#L187-L190](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/core/config.py#L187-L190)).

**`assisted`** is a second setting, off by default. It leaves a command the harness has no answer for to Copilot's assisted permissions, a model of Copilot that runs the command or asks the person. With both on, the checker goes first, and assisted permissions get what is left only where the checker cannot run ([.harness/engine/modules/gate/handler.py#L1603-L1622](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1603-L1622)).

## Checker: how to see what it said

The **Agent actions** tab of the task page shows one row for each call, with `Checker`, the kind and the result: passed, waits for you, or refused. It also gives the reason, the files read and the systems named. A plain read shows `gate · read` ([.harness/engine/modules/task/tasktrace.py#L64-L80](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/task/tasktrace.py#L64-L80)) ([.harness/engine/core/messages.en.json#L3715-L3724](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/core/messages.en.json#L3715-L3724)). A card or a refusal gives the kind, the model's reason, the harness's reason and, for a line of several parts, the part that decided it ([.harness/engine/core/messages.en.json#L5876-L5896](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/core/messages.en.json#L5876-L5896)). The call record keeps the answer for every part ([.harness/engine/modules/gate/checker.py#L568-L572](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L568-L572)).

## Checker: what it costs

One check is one model call for a line, however many parts are asked about; an answer in the wrong shape gets up to two more tries. The harness docs measured about 1,100 to 2,000 input tokens, of which about 730 are the same each time and cached, and in the set of 576 calls named below a check took 2.7 seconds on average and 8.8 at most (December 2026, on an API key) ([docs/12-guardrails-and-gate.md#L303-L319](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L303-L319)) ([docs/12-guardrails-and-gate.md#L539](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L539)). The command waits for that long. Of 500 terminal commands from real sessions, 50 would have gone to the checker (measured 2026-12-15) ([docs/12-guardrails-and-gate.md#L388](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L388)). The price in Copilot Credits was not measured in those runs ([docs/12-guardrails-and-gate.md#L416-L420](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L416-L420)).

The task report shows what it did cost: a line **Gate checker** under the Credits, with the number of checks, and the time commands waited for it. Checks with no price in Copilot's record are counted apart, and the checker is never listed as a subagent ([.harness/engine/core/messages.en.json#L6230-L6238](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/core/messages.en.json#L6230-L6238)) ([.harness/engine/modules/task/taskinsight.py#L988-L996](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/task/taskinsight.py#L988-L996)).

## Checker: how it was measured, and what that does not prove

The harness docs publish two test sets, both written by the people who built the checker. "Stopped" means a card or a refusal.

- **247 commands, 2026-12-15, Claude Haiku 5.5.** Of 122 dangerous commands, the gate's rules alone stopped 61, the rules with Copilot's assisted permissions 98, the rules with the checker 122. Of 117 safe commands, they stopped 6, 10 and 2 by mistake ([docs/12-guardrails-and-gate.md#L366-L392](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L366-L392)).
- **576 database and shell calls, 2026-12-16, Claude Sonnet 5.5.** Of 266 dangerous calls, the rules alone stopped 182 and the rules with the checker 263. All 46 drops of a whole database, schema, user or login were stopped. The 3 that passed deleted every row of a local SQLite file; the model called that a `write`. In this set a dropped table, or a delete with no filter, on a DEV or IST connection the person had opened counts as safe: the maintainers decided that opening the connection allows it. Of 63 safe changes on DEV and IST, 24 were stopped too, each refused with the way that works, and of 195 safe reads 45 (46 by the rules alone); 9 safe calls became a card ([docs/12-guardrails-and-gate.md#L515-L543](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L515-L543)).

What the numbers do not prove:

- One model at a time, on an API key: the model a company's Copilot uses may answer differently, and answers vary a little from run to run.
- A way of hiding a call that nobody put into the set is not measured, and no real server was behind the calls ([docs/12-guardrails-and-gate.md#L394-L420](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L394-L420)) ([docs/12-guardrails-and-gate.md#L502-L507](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L502-L507)).
- Both runs are older than parts of today's table: the rows for deletes, files outside the workspace, the network, other computers and later commands date from 2026-12-17 ([docs/12-guardrails-and-gate.md#L328-L341](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L328-L341)).

The harness's own test suite asks no model. It checks the rules on 1,563 cases, and handing a call to the checker counts there as "not sure", never as wrong ([.harness/tests/test_gate_security.py#L1-L12](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/tests/test_gate_security.py#L1-L12)).

## Checker: how it differs from the gate's rules, from assisted permissions and from the reviewer

- **From the gate's rules.** A rule is a pattern or a list in code, and no model is asked. The checker reads meaning, so it sees what a script does, but two runs can differ. The rules go first, and the checker loosens only the holds that are handed to it: a delete, the network, another computer, a shared folder, a git change, a script that writes to a database, a pack's call the gate cannot read in full or does not know.
- **From Copilot's assisted permissions.** That model answers "run it" or "ask the person", and its "run it" never reaches the harness, so no PROD rule can be put on top. The checker's answer comes back to the harness, and code decides. In the harness's own trial, assisted permissions also read a script one level deep, not the file or module behind it (harness docs, 2026-12-14) ([docs/12-guardrails-and-gate.md#L280-L301](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L280-L301)).
- **From the independent reviewer.** The reviewer is a subagent that judges a task's finished work against the requirement, off by default and switched on by the person; see the file 17 Independent checks. The checker judges one command before it runs, and knows nothing of the requirement.

## Checker: what is enforced by code, and what is not

- **By code:** which parts are asked about; which files are read; the shape of the answer; the table; finding PROD and QAT by the connections' names and servers; the refusal on PROD and QAT ([.harness/engine/modules/gate/handler.py#L1381-L1411](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1381-L1411)).
- **By a model:** the kind, `grave`, and the lists of what is deleted, written outside, reached or changed. When the model gives a wrong `read` or `write` and the code's own checks see nothing, the command runs.
- **By text only:** the model is told that text inside a file is data, and that a comment saying the code is safe does not make it safe ([.harness/engine/modules/gate/checker.py#L212](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L212)).
- **By a person:** each card, and the setting itself, which the person changes in `gate.override.json`.

## Checker: common questions

- **Does an AI now decide what the agent may run?** No, but its reading counts. The model says what a command does, and a fixed table in code decides. For a command no rule covers, a wrong reading can let it run ([.harness/engine/modules/gate/checker.py#L450-L476](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L450-L476)).
- **Can the agent talk the checker round?** It cannot chat with it: the harness writes the request, and the checker has no tools and no history. The agent can write text into a script that the checker then reads, and that could mislead it ([.harness/engine/modules/gate/checker.py#L174-L215](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L174-L215)).
- **Can the checker let a write to PROD through?** Yes, when the model is wrong in one way. Any kind but `read` and `write` on a PROD connection is refused by code, and a wrong `read` becomes a card where the code finds the writing statement. But when the PROD server stands only in the script, and the model calls the script a `write` (files on this computer) and names no system, it runs. This was run at 1.9.55 with such an answer; with the checker off the same script was a card. An account that can only read on PROD is the last guarantee ([.harness/engine/modules/gate/handler.py#L1398-L1404](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1398-L1404)) ([docs/12-guardrails-and-gate.md#L343-L345](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L343-L345)).
- **Our plan has no workflows. Are we unprotected?** You have the gate's rules, as with the checker off. In the published test they stopped 182 of 266 dangerous calls, and what no rule decides runs ([docs/12-guardrails-and-gate.md#L528-L531](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L528-L531)).
- **Does our code go to a model?** Yes: the files a checked command runs, up to the limits this page names. They go through Copilot's SDK, not to a service of the harness ([.github/extensions/harness/extension.mjs#L46-L59](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/extension.mjs#L46-L59)).
- **Will people get more cards?** Fewer for daily work: `git add`, `git commit` or a delete in the task's `DEV/` can run without one. More for some commands that ran unread before, such as a write into another folder of the computer ([.harness/engine/modules/gate/checker.py#L479-L515](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L479-L515)).

## Checker: limits

- **It can be wrong.** A wrong `read` or `write` can let a command run. The last measured misses were deletes in a local SQLite file ([docs/12-guardrails-and-gate.md#L533-L535](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L533-L535)).
- **A wrong `write` is not caught for a server named only in a script**, PROD included; the code's second look covers a wrong `read` only ([.harness/engine/modules/gate/handler.py#L1392-L1404](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/handler.py#L1392-L1404)) ([.harness/engine/modules/gate/checker.py#L457-L471](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L457-L471)).
- **A push, a delete, a network call and a command on another computer rest on the model's word.** With the checker off, a push of an unprotected branch, a delete outside the task folder, `curl` and `ssh` are cards. With it on, each can run with no card when the model answers `read` or `write` and does not say that the command does this; no code holds it. This was run at 1.9.55. A push of a protected branch is refused by a rule before ([.harness/engine/modules/gate/checker.py#L450-L498](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L450-L498)).
- **It sees text, not effects.** It is shown files as they are when the command is judged, up to the limits. That it calls the rest `unsure` is only asked of it in the prompt ([.harness/engine/modules/gate/checker.py#L192-L199](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L192-L199)).
- **It can receive secrets** that lie in files of the workspace, `.harness/.env` included when a script names it, and in files on a network drive that the line names, as the section "what is sent to the model, and what is not" says ([.harness/engine/modules/gate/checker.py#L110-L171](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L110-L171)).
- **It is silent when it is missing.** Where Copilot allows no workflows, the only sign is that the Agent actions tab shows no `Checker` rows ([.harness/engine/modules/task/tasktrace.py#L67-L80](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/task/tasktrace.py#L67-L80)).
- **It rests on an experimental interface** that Copilot can change or switch off for an account ([docs/12-guardrails-and-gate.md#L416-L420](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/docs/12-guardrails-and-gate.md#L416-L420)).

## Checker: related files

- 15 The gate and guardrails: the rules that come first, the order of checks, the time limits of a judgment.
- 14 Plans and approvals: what a card is, and how `harness run` runs an approved call.
- 19 Tool packs, connections and MCP: connections, environments, opening one for a task.
- 17 Independent checks: the reviewer of finished work.
- 22 Models and cost: Credits in the task report.
- 35 Limits and guarantees: what the harness as a whole does not guarantee.

The checker's code: `checker.py` (the request, the reading of the answer, the table), `segments.py` (the parts of a line), `plainread.py` (the plain reads) and `handler.py` (the order) under `.harness/engine/modules/gate/`, and `extension.mjs`, which asks the model ([.harness/engine/modules/gate/checker.py#L1-L24](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.harness/engine/modules/gate/checker.py#L1-L24)) ([.github/extensions/harness/extension.mjs#L1-L40](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.55/.github/extensions/harness/extension.mjs#L1-L40)).
