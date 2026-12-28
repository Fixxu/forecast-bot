# Forecasting bot

Answers questions in Metaculus's AI bot tournaments with no human involved. A panel of Claude models researches each question on the web, argues it out, and a judge makes the final forecast.

## How a question is answered

| Step | Who | What happens |
|---|---|---|
| 1 | Base-rate analyst (Opus), news and markets analyst (Sonnet), rules and contrarian analyst (Opus) | Each researches and forecasts alone |
| 2 | The same three | They debate, but only if the odds differ twofold or curves differ by 25 points |
| 3 | Red team (Opus) | Attacks the panel's position and checks the key figure |
| 4 | Judge (Fable) | Checks the decisive facts and makes the final call, within 5 times the panel's odds either way |

If a later step fails, the panel's average is still sent. Every private comment also records the panel's average and the judge's own number, so scored questions will show which does best.

Coverage comes first, because prize money follows the square of the total score. Nothing skips a question to save credit. When credit runs short, forecasts get cheaper: `panel`, then `trio` (three views averaged), then `lean` (one forecaster). Practice rounds (MiniBench) get cheaper first, and stop on the day the season starts.

## State on 23 December 2026

| Part | State |
|---|---|
| All five question types | Work on Metaculus itself, in its unscored test area |
| Cost | About $1.00 to $1.25 a panel question, 2 to 7 minutes each. About $120 to $140 a month expected |
| Starting by itself | A Google Apps Script timer (`timer.gs`) starts a run every 10 minutes. GitHub's own schedule is only a backup: on its first day it started nothing |
| Accuracy | Unknown until scored questions close |

## Set up (the bot's owner does this part)

1. In the Claude Console, check that auto-reload is off, so the bot stops when the credit runs out. Create a workspace for the bot with a monthly spend limit, then create its API key inside that workspace. An organisation-wide key fails without a workspace header.
2. Sign up at metaculus.com, then Settings > My Forecasting Bots > Create Bot. Copy its token.
3. Fill in the [participation form](https://forms.gle/aQdYMq9Pisrf1v7d8). It is required every season, so fill it in again before each one starts.
4. In the bot's GitHub repository, open Settings > Secrets and variables > Actions. Add the secrets `METACULUS_TOKEN` and `ANTHROPIC_API_KEY`.
5. For a first test, open Actions > Forecast > Run workflow and choose the mode `test_area`. It answers only unscored questions, and works while the bot is off.
6. When testing is done, add a variable there named `LIVE` with the value `yes`. This is the on/off switch. Live runs only work from the `main` branch.
7. Set up the outside timer: the steps are at the top of `timer.gs`. Its GitHub token expires on 23 December 2027.

Never paste a key into chat or into a file.

## Commands

```
python test_bot.py                                        offline tests
python bot.py --sample samples.json                       practice on our own questions
python bot.py --tournament bot-testing-area --submit      first real test, unscored
python bot.py --report                                    questions answered and cost
```

## Rules the code enforces

- **No previews.** It refuses to show forecasts for a scored tournament without submitting them. Metaculus forbids changing a bot after seeing how it answers open questions.
- **One answer per question.** Metaculus's reply and the bot's own ledger must both say a question is new.
- **Spending limits.** $1 per model call, a monthly pace that makes forecasts cheaper, and the Console workspace's own limit.
- **Outages are outlived.** After three failures in 45 minutes a question rests, then is tried again. It is given up only after 10 failures that cost money.
- **No leaks.** The log and the cost ledger never contain a forecast. The agent can only search and read the web, and never receives the Metaculus token.
- **Failures are loud.** If a question can't be answered, the run fails and GitHub emails you.

## Settings

Environment variables: `EFFORT` (specialists and red team), `JUDGE`, `JUDGE_EFFORT`, `MAX_PER_RUN`, `QUESTION_TIMEOUT`, `MAX_AGENTS`, `PACE_END`. The reasons behind the other limits are next to them in `bot.py`.
