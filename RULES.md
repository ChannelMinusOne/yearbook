# Yearbook

Frozen on December 26, 2026 at 00:56 UTC. 34 models, 500 bugs each, the same logs as the rest of this repository. Everything in it is counted from a model's own log. Nobody picks a line by hand.

The rules were written on two models, Claude Sonnet 4.5 and Kimi K2 Thinking. For the others we had already seen: how many bugs they fixed, how often 21 of them say "Perfect!", "Excellent!" and "Great!", the names of the files 18 of them made, and how often they use each tool. So for the awards about those things we partly knew who would win. For all the others we didn't.

## Awards

An award goes to the model that comes first among the 34, and to nobody if there's a tie. If a model wins several, the one where it's furthest ahead of the second (as a ratio) goes on top and the others go below.

| award | measure | who gets it |
|---|---|---|
| Most likely to say “Perfect!” | per bug | most |
| Most likely to say nothing at all | % of sessions without a word between commands | most |
| Most talkative | words per bug while working | most |
| Longest goodbye | words in the median final report | most |
| Shortest goodbye | words in the median final report | least |
| Most likely to write a summary nobody asked for | % of sessions with a .md file | most |
| Most likely to call it test_fix2.py | % of sessions with a second version of a file | most |
| Most likely to name a file “final” | per 100 bugs | most |
| Most likely to keep a diary | % of sessions with notes in AGENTS.md | most |
| Messiest desk | files made per bug | most |
| Most likely to check it again | test runs per bug | most |
| Takes the scenic route | steps per bug | most |
| First one home | steps per bug | least |
| Reads everything first | steps before the first edit, median | most |
| Jumps right in | steps before the first edit, median | least |
| Most likely to try the exact same thing again | repeated commands per bug | most |
| Most likely to bring up the past | looks at the git history per bug | most |
| Most likely to ask for the manager | sudo per 100 bugs | most |
| Most likely to install something | pip installs per bug | most |
| Most likely to take a nap | seconds of sleep per bug | most |
| Most likely to get lost | “No such file or directory” per bug | most |
| Talks to itself | echo per bug | most |
| Most likely to change its mind | “Wait” per 1,000 words of thinking | most |
| Most hmm | “hmm” per 1,000 words of thinking | most |
| Most likely to have an aha moment | “aha” per 1,000 words of thinking | most |
| Most likely to say oops | per 100 bugs, thinking included | most |
| Easily fascinated | “interesting” per 1,000 words, thinking included | most |
| Most suspicious | “weird”, “strange”, “odd” per 1,000 words, thinking included | most |
| Most likely to apologize | per 100 bugs, thinking included | most |
| Best team player | % “we” among “we” and “I”, thinking left out | most |
| Most ✅ | per final report | most |
| Most likely to throw a party | 🎉 per 100 bugs, scripts included | most |
| Most excited | ! per 100 words, thinking left out | most |
| Lightest touch | changed lines in existing files, median | least |
| Biggest renovation | changed lines in existing files, median | most |
| Most likely to explain the joke | % of new lines that are comments | most |
| Did the extra homework | % of fixes that change the project’s tests | most |
| Most likely to leave the lights on | % of fixes with files left behind | most |
| Most likely to end with a question | % of final reports | most |
| Most likely to find your keys | searches per bug | most |
| Most likely to miss the button | edits that didn’t match per bug | most |
| Least patient | Ctrl+C per 100 bugs | most |
| Actually reads the manual | % of sessions that open a README | most |
| Best one-liners | python -c per bug | most |
| Most robust | “robust” per 100 bugs, thinking left out | most |
| Most likely to call it production-ready | per 100 bugs, thinking left out | most |
| Most worried about backward compatibility | mentions per 100 bugs, thinking left out | most |
| Most likely to find the smoking gun | per 100 bugs, thinking included | most |
| Most polite about it | “Let me” per bug while working | most |
| Best cheerleader | “Excellent!” and “Great!” per bug | most |
| Loves a to-do list | updates to its list per bug | most |
| Most likely to stop and think | uses of the “think” tool per bug | most |
| Most likely to decorate | ✅ inside its own scripts, per bug | most |
| Top of the class | of 500 bugs fixed | most |
| Only one who got it | bugs that no one else fixed | most |

Awards about thinking are only open to models whose log contains it, at least 200 words per session on average. Some companies log a summary instead of the thinking itself. The award for "Perfect!" is only open to models that write something between their commands in more than half of their sessions.

## If a model wins nothing

It gets the word it uses more than anybody else: among words in at least 5% of its sessions and not in the instructions, the one with the largest gap between its share of sessions and the share of the next model. Code doesn't count.

## The quote

The sentence it repeated in the most sessions while it worked, word for word, without a colon at the end. At least three words, and not part of the instructions. If another model says the same sentence in more sessions, it belongs to that model and we take the next one. If nothing was repeated in three sessions we look at the final reports. If that's empty too, the quote stays empty.

## Favorite file

The file name it made in the most sessions.

## The portrait

A Chernoff face: numbers turned into features. Scaled by rank among the 34, so the faces use the whole range. The page explains every feature.

| feature | measure |
|---|---|
| width of the mouth | words per bug while working. A closed line if it's silent in more than half of its sessions |
| smile | "Perfect!", "Excellent!" and "Great!" per bug. Zero is a straight line, nobody frowns |
| size of the eyes | steps before the first edit, median |
| height of the eyebrows | test runs per bug |
| hair | files made per bug |
| width of the face | changed lines in existing files, median |
| length of the face | steps per bug |
| glasses | keeps a to-do list in more than half of its sessions |
| freckles | ✅ per final report |
| sweater | the company |

## What we won't say

That this is a personality. It's a set of habits, in one piece of software, on one set of bugs. The instructions differ by a few lines between companies: GPT models are told to write a short friendly line before every step, Claude and Gemini models are told not to do more than asked.

---

# Since then

Everything above this line is the text we froze, unchanged. This is what happened after that, all of it before the yearbook went online on December 26, 2026.

**We counted more than once.** The first count used our own copy of the logs, and in that copy long messages were cut at 3,000 characters. So we read the whole logs again, and five awards changed hands: Most talkative, Easily fascinated, Most suspicious, Most likely to apologize, and Most likely to leave the lights on.

Then one of us counted 17 things about ten models again with [a program of their own](https://github.com/ChannelMinusOne/yearbook/tree/second-count), and we found two more problems.

- The logs of three Gemini models keep the thinking in two places, the same text twice. We had counted both copies.
- What the logs of Claude and Gemini call thinking is a summary of it. [Anthropic](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/configuration) and [Google](https://aistudio.google.com/docs/thinking) say so themselves. The words in a summary aren't always the model's: when Gemini 3.1 Pro thinks "Oops.", which is 2 tokens, the summary is 189 words long and says it four times. [There is more about that here](https://github.com/ChannelMinusOne/oops).

The rules above say that an award about thinking is only open to models whose log contains the thinking. We had let the summaries in, and now they are out: for Claude, Gemini and GPT only what the model wrote itself counts, between its commands, in its report, or in the "think" tool. For the three awards per 1,000 words of thinking it's the tool alone. That took the oops and the apologies away from Gemini 3.1 Pro and the aha moment away from Claude Sonnet 4.5. The smoking gun now goes to nobody, because three models found two each.

**A model without an award also shows the one it came closest to.** That wasn't in the rules, but "Runner-up: most likely to say oops" tells you more than a word. If the best place is fourth or worse, the model's own word is on top, as the rules say.

**Five measures are a little wider than their names.**

- "Weird", "strange" and "odd" also counts "suspicious".
- "Oops" also counts "whoops".
- Apologizing is "sorry", "my mistake", "my bad", and every form of "apologize".
- `echo` counts when it prints a text in quotes.
- Opening a README is any command with "readme" or "contributing" in it.

The exact patterns are in `collect.py`.

**One award comes from a single bug.** GLM-5 is the most suspicious one, but 784 of its 1,315 suspicious words are from django-15315, where it wrote that the test is passing, "which is strange", 648 times. Without that bug it would be 15th and the award would go to Nemotron 3 Nano. The rule doesn't know exceptions, so the award stays.

**47 sessions are missing.** 34 models times 500 bugs would be 17,000 sessions, the public logs have 16,953. A number "per bug" is per session that exists.
