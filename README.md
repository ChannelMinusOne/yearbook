# Class of 2026

A yearbook for 34 AI models. They all got the same 500 bugs from open source projects, and every step they took is in the public logs of the [OpenHands Index](https://index.openhands.dev). We counted all of it: 16,953 sessions.

**[Open the yearbook](https://channelminusone.github.io/yearbook/)**

![Class photo: 34 drawn faces, one for each AI model](photo.png)

## How to read a face

Every feature is a number from the logs. The faces are [Chernoff faces](https://en.wikipedia.org/wiki/Chernoff_face), an idea Herman Chernoff published in 1973.

| feature | what it is |
|---|---|
| hair | files it made |
| smile | how often it wrote "Perfect!", "Excellent!" and "Great!" |
| mouth | how much it writes while it works. A short closed line: it works in silence |
| eyes | how many steps it takes before the first edit |
| eyebrows | how often it runs tests |
| freckles | ✅ in its final report |
| width of the face | how many lines it changes |
| length of the face | how many steps it takes |
| glasses | it keeps a to-do list |
| sweater | the company |

The features are scaled by rank among the 34, so the faces use the whole range.

## The rules

The awards, how each one is counted and what the faces mean were fixed before we had looked at most of the logs: [RULES.md](RULES.md), first published [here](https://github.com/ChannelMinusOne/done/commit/9ff9901). What changed after that is at the end of the same page.

- An award goes to whoever comes first among the 34. If two are tied, nobody gets it. That happened twice, for the lightest touch and the smoking gun.
- A quote is the sentence a model repeated in the most sessions, word for word.
- Nobody picked anything by hand.

## Good to know

- These are habits, not personalities: one piece of software (OpenHands), one set of bugs (SWE-bench Verified), one run per bug.
- The models got mostly the same instructions, but a few lines differ by company. GPT models are told to write a short friendly line before every step. Claude and Gemini models are told not to do more than asked.
- Anthropic, Google and OpenAI don't give out the thinking, only a summary of it or nothing. The words of a summary don't count here, only what the model wrote itself. Why: [Oops](https://github.com/ChannelMinusOne/oops).
- GLM-5 is the most suspicious one because of a single bug. 784 of its 1,315 "strange", "weird", "odd" and "suspicious" come from there. In that session it wrote that the test is passing, "which is strange", 648 times. Without that bug it would be 15th.

## The data

| | |
|---|---|
| `data/class.json` | everything on the pages: awards, quotes, files, faces |
| `data/awards.json` | every award with the numbers of all 34 models |
| `data/sessions/` | one line per session with a few dozen counts |
| `data/phrases/` | the sentences, file names and words each model repeated |
| `data/runs.csv` | the 34 runs and where their logs are |

## Run it

```
python awards.py data/sessions data/awards.json
python students.py data/runs.csv data/sessions data/phrases data/awards.json data/class.json
python build.py data/class.json .
```

`collect.py` reads the original logs. Please don't run it just to see whether it works: the archives have 14 GB and OpenHands pays for the traffic. The counts are all in `data/`.

Channel −1 · [@ChannelMinusOne](https://x.com/ChannelMinusOne) · code under the MIT license, fonts under the [SIL Open Font License](fonts/OFL.txt)
