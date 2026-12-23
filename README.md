# Forecasting bot

Answers questions in Metaculus's AI bot tournaments with no human involved. Claude researches each question on the web, forecasts it three times, and the bot posts the average with its reasoning.

## State on 23 December 2026

| Part | State |
|---|---|
| Forecasting: yes/no, multiple choice, number, count, date | Works. Tested on 5 self-written questions and 10 in Metaculus's unscored test area |
| Cost | $0.13 per forecast, $0.35 per question with three. About $48 a month for 90 season and 120 practice questions. The 10 test-area questions averaged $0.34, highest $0.80 |
| Fetching, submitting, commenting, retrying, never answering twice | Works against a local stand-in for Metaculus |
| Real Metaculus account | Works. 10 of 10 test-area questions answered on 23 December 2026, and a second run answered none twice |
| GitHub schedule and API key | Both keys work in manual runs. The 20-minute schedule is not proven until the bot is switched on |
| Outside timer that starts a run if GitHub skips one | Not built |

## Set up (the bot's owner does this part)

1. In the Claude Console, check that auto-reload is off, so the bot stops when the credit runs out. Create a workspace for the bot with a monthly spend limit, then create its API key inside that workspace. An organisation-wide key fails without a workspace header.
2. Sign up at metaculus.com, then Settings > My Forecasting Bots > Create Bot. Copy its token.
3. Fill in the [participation form](https://forms.gle/aQdYMq9Pisrf1v7d8). It is required every season, so fill it in again before each one starts.
4. In the bot's GitHub repository, open Settings > Secrets and variables > Actions. Add the secrets `METACULUS_TOKEN` and `ANTHROPIC_API_KEY`.
5. For a first test, open Actions > Forecast > Run workflow and tick the test area box. It answers only unscored questions, and works while the bot is off.
6. When testing is done, add a variable there named `LIVE` with the value `yes`. This is the on/off switch.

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
- **One answer per question.** Answered questions are skipped.
- **Spending limits.** $0.60 per forecast and $8 a day, and it stops when the monthly credit runs out.
- **No leaks.** The log and the cost ledger never contain a forecast. The agent can only search and read the web, and never receives the Metaculus token.
- **Failures are loud.** If a question can't be answered, the run fails and GitHub emails you.

## Settings

Environment variables: `MODEL`, `EFFORT`, `RUNS`, `MAX_PER_RUN`, `MAX_PER_DAY`, `QUESTION_TIMEOUT`. Practice rounds always use one forecast per question because their prizes are small.
