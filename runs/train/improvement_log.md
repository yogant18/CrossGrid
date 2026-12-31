# Improvement log

Written by the program. Target: every persona solves 5 or 6 of 8.

| Round | News date | Policy | sports_fan | entertainment_fan | current_affairs_fan | Average distance from 5-6 |
|---|---|---|---|---|---|---|
| 1 | 2026-12-23 | v0 | 8 | 8 | 8 | 2.0 |
| 2 | 2026-12-24 | v1 | 7 | 8 | 8 | 1.667 |
| 3 | 2026-12-25 | v2 | 4 | 3 | 2 | 2.0 |
| 4 | 2026-12-26 | v3 | 7 | 6 | 7 | 0.667 |
| 5 | 2026-12-27 | v4 | 5 | 4 | 4 | 0.667 |

## Round 1: news of 2026-12-23

- Player hash: `c75ce5a739b7880d`
- What happened: In Round 1, all three personas solved 8 of 8 words (sports_fan 8, entertainment_fan 8, current_affairs_fan 8), well above the target of 5 or 6. Every persona solved all 4 headline words and all 4 non-headline words, all 3 topics (sports 3 of 3, entertainment 2 of 2, current_affairs 3 of 3), and every familiarity level including familiarity=2 (1 of 1). The clues at directness=3 gave away answers through near-definitions and obvious cues, such as defining booking as an advance ticket reservation, binge as a marathon holiday session of watching shows, and playoffs as a postseason stage, and pairing titles or roles with first names for Rubio and Jansen, so neither reading full stories nor seeing headlines was needed to solve them.
- Review of the last changes: Round 1 is the first round and last_predictions is empty, so there are no earlier changes to keep, adjust, or reverse.
- **Changed clue_directness.sports**: 3 -> 2
  - Evidence: All three personas solved 3 of 3 sports words at directness=3 (ODISHA, JANSEN, PLAYOFFS), including 1 of 1 non-headline sports word (PLAYOFFS, solved via a direct postseason definition).
  - Reason: Lowering sports clue directness from 3 to 2 reduces obvious definitions and identifying giveaways so solvers rely more on story context and crossings, nudging scores down from 8 toward 5 or 6 while keeping topic difficulty balanced.
  - Prediction: sports_fan scores 4-7 next round
- **Changed clue_directness.entertainment**: 3 -> 2
  - Evidence: All three personas solved 2 of 2 entertainment words at directness=3 (BOOKING, BINGE), including 1 of 1 non-headline word (BINGE), because both clues gave near-dictionary definitions.
  - Reason: Lowering entertainment clue directness from 3 to 2 makes clues less like synonyms or definitions so off-topic solvers face real difficulty while entertainment_fan retains an edge from full stories.
  - Prediction: entertainment_fan scores 5-7 next round
- **Changed clue_directness.current_affairs**: 3 -> 2
  - Evidence: All three personas solved 3 of 3 current_affairs words at directness=3 (WIKIMEDIA, MORAN, RUBIO), including 2 of 2 non-headline words (WIKIMEDIA, RUBIO) and the only familiarity=2 word (MORAN).
  - Reason: Lowering current_affairs clue directness from 3 to 2 removes easy giveaway phrasing like full job title plus first name and platform brand markers, pulling scores down evenly across all three personas without stacking extra setting changes after just one round.
  - Prediction: current_affairs_fan scores 5-7 next round

## Round 2: news of 2026-12-24

- Player hash: `c75ce5a739b7880d`
- What happened: All three personas are still solving far above the 5-6 target. In round 1 (directness 3), sports_fan, entertainment_fan, and current_affairs_fan all scored 8/8. In round 2 (directness 2), sports_fan scored 7/8 while entertainment_fan and current_affairs_fan both stayed at 8/8. The only miss across all 48 attempts was sports_fan missing 8A BANNER (entertainment, in_headline=False, directness=2, guessing BANKSY). Across both rounds, headline answers were solved 8/8 by every persona (24/24 total), familiarity=3 was solved 11/12 by sports_fan and 12/12 by the others, and familiarity=4 was 3/3 for all personas. Even at directness=2, clues remained easy giveaways: four round-2 clues were fill-in-the-blanks or handed over the rest of a name or phrase (3D, 4A, 6A, 7D), and 1A and 5D gave near-dictionary definitions.
- Last prediction (clue_directness.sports): sports_fan scores 4-7. Real score: 7. Came true.
- Last prediction (clue_directness.entertainment): entertainment_fan scores 5-7. Real score: 8. Did not come true.
- Last prediction (clue_directness.current_affairs): current_affairs_fan scores 5-7. Real score: 8. Did not come true.
- Review of the last changes: All three round-1 changes lowered clue_directness from 3 to 2. The sports prediction (4-7) barely came true at 7/8, while both entertainment (predicted 5-7, actual 8) and current_affairs (predicted 5-7, actual 8) missed because scores barely moved. Keep all three clue_directness settings at 2 rather than reversing them, because the puzzles are still far too easy (7-8/8). Before dropping directness all the way to 1, we should address the bigger reasons scores stayed high: too many free headline words, high familiarity, and the creator still writing fill-in-the-blank and name-completion clues.
- **Changed headline_share**: 0.5 -> 0.25
  - Evidence: Across rounds 1 and 2, in_headline=True answers were solved 8/8 by sports_fan, 8/8 by entertainment_fan, and 8/8 by current_affairs_fan (24/24 overall). The only miss so far was on an in_headline=False clue (8A).
  - Reason: Because every persona reads all headlines, keeping half the puzzle in headlines gives off-topic readers 4 free clues. Lowering headline_share from 0.5 to 0.25 means 6 of 8 answers will come from full story details rather than headlines.
  - Prediction: sports_fan scores 4-6 next round
- **Changed familiarity**: 3 -> 2
  - Evidence: familiarity=3 answers were solved 11/12 by sports_fan and 12/12 each by entertainment_fan and current_affairs_fan, while familiarity=4 was 3/3 for everyone. Only one word so far had familiarity=2 (5A MORAN, which was also in a headline at directness=3).
  - Reason: Lowering target familiarity from 3 to 2 brings in less universally known words from the stories, reducing free solves for personas who did not read the full article while remaining solvable for readers who did.
  - Prediction: current_affairs_fan scores 5-7 next round
- **Changed add_lesson**: None -> Avoid fill-in-the-blank clues and never include the rest of a person's name or a fixed phrase in the clue.
  - Evidence: Round 2 scores remained 7/8, 8/8, and 8/8 at directness=2 because multiple clues gave away half the answer directly: 4A (first and middle name before a blank), 6A (first name before a blank), 7D (first word blanked in a two-word sport name), and 3D (surname given). Round 1 also gave first names in 4D and 6D.
  - Reason: Lowering the directness number did not stop giveaway clue formats. A general rule banning fill-in-the-blanks and partial names or phrases forces clues to rely on actual story context and indirect description.
  - Prediction: entertainment_fan scores 5-7 next round

## Round 3: news of 2026-12-25

- Player hash: `c75ce5a739b7880d`
- What happened: Scores plunged from 8/8/8 in Round 1 and 7/8/8 in Round 2 to 4 (sports_fan), 3 (entertainment_fan), and 2 (current_affairs_fan) in Round 3. In Round 3, all three personas still did well on their own topics (sports_fan 3/3 sports, entertainment_fan 2/3 entertainment with a one-letter typo AHLAVAT, current_affairs_fan 2/2 current affairs), but they collapsed on off-topic non-headline words. Seven of the eight Round 3 answers were people's names (LACHIT, AHLAWAT, BOLAND, NADER, SUJEET, CHIA, TORRES) and only one (DRAGNET) was a general noun. Current affairs fan had no guess on four clues (AHLAWAT, NADER, SUJEET, CHIA) and guessed wrong sports surnames on two others (STARC, OLMO). Sports fan missed NADER by one letter (NADIR) and stopped before trying CHIA after three misses, while entertainment fan missed AHLAWAT by one letter (AHLAVAT), guessed wrong names/synonyms (STARC, MORATA, OPERATION), and stopped before trying SUJEET after four misses. Across all rounds, headline words remain very easy (9/10, 10/10, 9/10) while familiarity=2 words are much harder (3/7, 4/7, 3/7) than familiarity=3 words (13/14, 12/14, 12/14).
- Last prediction (headline_share): sports_fan scores 4-6. Real score: 4. Came true.
- Last prediction (familiarity): current_affairs_fan scores 5-7. Real score: 2. Did not come true.
- Last prediction (add_lesson): entertainment_fan scores 5-7. Real score: 3. Did not come true.
- Review of the last changes: Keep headline_share at 0.25: the prediction for sports_fan (4 to 6) came true at 4, and lowering it from 0.5 removed excessive free solves since headline words were solved 28/30 times overall; with only 2 headline words, there is healthy room for clues to decide the 5-6 target. Reverse familiarity from 2 back to 3: the prediction for current_affairs_fan (5 to 7) failed badly at 2 because familiarity=2 combined with no fill-in-the-blank clues produced obscure off-topic names that solvers had no guess for. Keep the fill-in-the-blank lesson rather than removing it: its prediction for entertainment_fan (5 to 7) failed at 3 because all three changes stacked together at once and removing rest-of-name hints steered the creator into bare first-name/surname trivia clues, not because banning fill-in-the-blanks is bad; instead, pair it with a lesson discouraging bare name clues.
- **Changed familiarity**: 2 -> 3
  - Evidence: All-rounds familiarity=2 solve rates are 3/7 (sports_fan), 4/7 (entertainment_fan), and 3/7 (current_affairs_fan), versus 13/14, 12/14, and 12/14 for familiarity=3. In Round 3 specifically, lowering familiarity to 2 coincided with scores dropping to 4, 3, and 2, and current_affairs_fan had no guess on four of the six familiarity=2 words (AHLAWAT, NADER, SUJEET, CHIA).
  - Reason: Restoring familiarity to 3 while keeping headline_share at 0.25 and directness at 2 should lift scores out of the 2-4 floor without jumping back to Round 2's 7-8 ceiling, because solvers will no longer get four free headline words or fill-in-the-blank giveaways (note that Round 3's two familiarity=3 non-headline sports clues, BOLAND and TORRES, were still missed by both off-topic personas).
  - Prediction: current_affairs_fan scores 4-6 next round
- **Changed target_crossings**: 8 -> 9
  - Evidence: In Round 3, two misses were off by a single letter (sports_fan wrote NADIR for NADER; entertainment_fan wrote AHLAVAT for AHLAWAT), and both sports_fan and entertainment_fan guessed a 9-letter synonym (OPERATION) for DRAGNET. Sports_fan also quit after three misses without trying CHIA, and entertainment_fan quit after four misses without trying SUJEET.
  - Reason: A small increase from 8 to 9 crossing letters gives solvers slightly stronger letter constraints to prevent one-letter spelling misses and wrong synonym guesses, helping them stay in the puzzle long enough to reach the 5-6 range without making headlines or clues trivially direct.
  - Prediction: sports_fan scores 4-6 next round
- **Changed add_lesson**: None -> Prefer clues for general terms over bare first names or surnames, and give concrete distinguishing details rather than vague descriptions.
  - Evidence: After adding the ban on rest-of-name and fill-in-the-blank clues in Round 3, 7 of 8 answers were people's names (LACHIT, AHLAWAT, BOLAND, NADER, SUJEET, CHIA, TORRES) with generic prompts like surname or first name of a role, leading to wrong-person guesses (STARC for BOLAND, MORATA/OLMO for TORRES) and four no-guesses by current_affairs_fan.
  - Reason: Steering clue and word choices away from bare name trivia toward general vocabulary and concrete context keeps the Round 2 ban on giveaway fill-in-the-blanks while making non-headline clues fairly solvable by off-topic personas.
  - Prediction: entertainment_fan scores 4-6 next round

## Round 4: news of 2026-12-26

- Player hash: `c75ce5a739b7880d`
- What happened: In Round 4 (familiarity 3, target_crossings 9, headline_share 0.25, directness 2 on all topics), scores bounced back from Round 3's low (4, 3, 2) to sports_fan 7, entertainment_fan 6, and current_affairs_fan 7. Only entertainment_fan landed inside the 5-6 target band, while the other two were slightly too easy. Six of the eight words (GRAZING, GROSS, GOVARDHAN, JINDAL, SPINNER, PANDAL) were solved by all three personas. Only two words caused misses: SINGLA (current_affairs, familiarity 2, non-headline surname) was missed by sports_fan and entertainment_fan, and CYCLE (sports, familiarity 3, non-headline) was missed by entertainment_fan and current_affairs_fan. Both headline words (GOVARDHAN, JINDAL) and all three entertainment words (GROSS, GOVARDHAN, PANDAL) were solved 3 of 3. Across all four rounds, headline answers are solved 34 of 36 times (11 of 12 sports_fan, 12 of 12 entertainment_fan, 11 of 12 current_affairs_fan) compared with non-headline rates of 15 of 20, 13 of 20, and 14 of 20.
- Last prediction (familiarity): current_affairs_fan scores 4-6. Real score: 7. Did not come true.
- Last prediction (target_crossings): sports_fan scores 4-6. Real score: 7. Did not come true.
- Last prediction (add_lesson): entertainment_fan scores 4-6. Real score: 6. Came true.
- Review of the last changes: First, familiarity 2 to 3 missed its prediction (current_affairs_fan 7 vs expected 4-6): restoring familiarity to 3 sharply reduced obscure bare names and pushed all scores up by 3 to 5 words from Round 3. Keep familiarity at 3 because familiarity 2 crashed scores across all rounds (3 of 8, 4 of 8, 4 of 8 solved) and should not be reversed. Second, target_crossings 8 to 9 missed its prediction (sports_fan 7 vs expected 4-6): adding a crossing letter on top of familiarity 3 gave extra solving help when scores were already rebounding above target. Reverse target_crossings back to 8. Third, the added lesson preferring general terms with concrete distinguishing details came true (entertainment_fan 6 vs expected 4-6) and reduced bare name clues from 7 in Round 3 to 2 in Round 4. Keep both existing lessons.
- **Changed headline_share**: 0.25 -> 0
  - Evidence: Across all rounds, in_headline=True answers were solved 11 of 12 by sports_fan, 12 of 12 by entertainment_fan, and 11 of 12 by current_affairs_fan. Non-headline rates were 15 of 20, 13 of 20, and 14 of 20. In Round 4 both headline answers (GOVARDHAN, JINDAL) were solved by all three personas, helping push sports_fan and current_affairs_fan to 7.
  - Reason: Removing headline-visible answers eliminates roughly two near-guaranteed freebies per puzzle (especially off-topic) without dropping back to obscure familiarity-2 words, gently pulling scores from 7, 6, 7 into 5-6.
  - Prediction: current_affairs_fan scores 5-6 next round
- **Changed target_crossings**: 9 -> 8
  - Evidence: Raising target_crossings from 8 to 9 in Round 4 coincided with sports_fan scoring 7 (missing the predicted 4-6 range) and current_affairs_fan scoring 7, with 6 of 8 words solved by everyone.
  - Reason: Reversing last round's increase trims excess crossing-letter hints while keeping the puzzle grid solvable and avoiding another crash.
  - Prediction: sports_fan scores 5-6 next round
- **Changed clue_directness.entertainment**: 2 -> 1
  - Evidence: In Round 4 all three entertainment words (GROSS, GOVARDHAN, PANDAL) were solved by every persona (9 of 9), using very direct definitions at directness 2. Across all rounds, sports_fan solved 3 of 6 non-headline entertainment words and 7 of 11 total, while current_affairs_fan solved 4 of 6 non-headline and 8 of 11 total, and entertainment_fan solved 10 of 11.
  - Reason: Making entertainment clues slightly more indirect targets the easiest topic in Round 4 so sports_fan and current_affairs_fan drop roughly half a to one point off their 7s, while entertainment_fan's full story access should keep them comfortably at 5 or 6.
  - Prediction: sports_fan scores 5-6 next round

## Round 5: news of 2026-12-27

- Player hash: `c75ce5a739b7880d`
- What happened: Round 5 scores dropped from 7/6/7 in Round 4 to 5/4/4 (sports_fan 5, entertainment_fan 4, current_affairs_fan 4). Only sports_fan stayed inside the 5-6 target. Removing all headline words left fewer accessible entry points, and non-sports fans missed all three sports words (MANDHANA, FANDOM, VAIBHAV). Across all rounds, headline words are solved far more often than non-headline words (sports_fan 11 of 12 vs 20 of 28, entertainment_fan 12 of 12 vs 17 of 28, current_affairs_fan 11 of 12 vs 18 of 28), and non-headline sports words are by far the hardest off-topic category (entertainment_fan and current_affairs_fan each 4 of 11 vs 10 of 11 for sports_fan). Two clues in Round 5 also caused avoidable mix-ups: VAIBHAV did not state first name vs surname (sports_fan guessed SOORYAV), and MANDHANA did not indicate women's cricket (both non-sports fans guessed male captains).
- Last prediction (headline_share): current_affairs_fan scores 5-6. Real score: 4. Did not come true.
- Last prediction (target_crossings): sports_fan scores 5-6. Real score: 5. Came true.
- Last prediction (clue_directness.entertainment): sports_fan scores 5-6. Real score: 5. Came true.
- Review of the last changes: The drop in headline_share from 0.25 to 0 missed its prediction (current_affairs_fan scored 4, below the predicted 5-6), so it should be reversed back to 0.25. Reducing target_crossings from 9 to 8 hit its prediction (sports_fan scored 5) and should be kept at 8. Lowering clue_directness.entertainment from 2 to 1 also hit its prediction (sports_fan scored 5) and gave only 2 words of data so far (DUO solved by all, RISHI solved only by entertainment_fan), so keep it at 1 for another round rather than reversing immediately.
- **Changed headline_share**: 0 -> 0.25
  - Evidence: Moving headline_share from 0.25 to 0 dropped scores from 7/6/7 in Round 4 to 5/4/4 in Round 5, missing the 5-6 prediction for current_affairs_fan (actual 4). All-round headline solve rates are 11 of 12 (sports_fan), 12 of 12 (entertainment_fan), and 11 of 12 (current_affairs_fan), versus non-headline rates of 20 of 28, 17 of 28, and 18 of 28.
  - Reason: Restoring roughly 2 headline-visible answers per puzzle reverses last round's overshoot and gives lagging personas reliable entry points while keeping target_crossings at 8 and clue_directness.entertainment at 1 so scores do not rebound to 7.
  - Prediction: current_affairs_fan scores 5-6 next round
- **Changed clue_directness.sports**: 2 -> 3
  - Evidence: Non-headline sports is the weakest off-topic category across all rounds: entertainment_fan 4 of 11 and current_affairs_fan 4 of 11, versus sports_fan 10 of 11. In Round 5 both entertainment_fan and current_affairs_fan missed all three sports words (MANDHANA, FANDOM, VAIBHAV).
  - Reason: Making sports clues one step more direct primarily helps entertainment_fan and current_affairs_fan close the large off-topic gap on sports answers without adding much to sports_fan, who already solves nearly all sports clues.
  - Prediction: entertainment_fan scores 5-6 next round
- **Changed add_lesson**: None -> When a clue refers to a person, state whether the answer is a first name or surname and include the exact category (such as women's or men's division, sport, or role) to prevent mix-ups.
  - Evidence: In Round 5, sports_fan missed VAIBHAV by guessing the player's surname (SOORYAV), and both entertainment_fan and current_affairs_fan missed MANDHANA by guessing male captains (ROHITSHR, SURYA).
  - Reason: Clarifying name part and key category prevents solvers who know the context from wasting guesses on the wrong part of a name or the wrong division, improving fairness without inflating overall easiness.
  - Prediction: sports_fan scores 5-6 next round
