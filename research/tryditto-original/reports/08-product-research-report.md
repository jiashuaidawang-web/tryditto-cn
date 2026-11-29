# TryDitto onboarding product notes

Observed 2026-11-29 (Asia/Shanghai) in a visible browser at `https://app.tryditto.com/onboarding`. This is a record of what the screen did. It is not a matching model and it does not score answers.

The agent stopped on the photo card at step 18 of 35 and did not click Next there. An identity document was already visible in a photo slot; that screenshot was deleted and the document is not described. The user then passed that card. The walk continued through dating help at step 33 of 34. Next on that card left onboarding. No 34th card appeared. Verify with iMessage was not clicked. No message was sent and no payment was made.

## What this session was

`/onboarding` redirected to login. After sign-in, the first card was the name question at step 1/29. Before that card, the session already had `isStudent` = No, an email present, and email verification marked verified. The student branch and school-email verification were not reopened.

The step counter is not fixed. It was 29 on the name card, 31 after the dating-target card, and 35 after hobbies. The extra steps matched cards that appeared: two position cards, then a chip card and a text card for Cooking and the same pair for Music.

## Cards opened

| Step | Card | What the screen asked | Selection rule seen |
| --- | --- | --- | --- |
| 1/29 | name | what's your name? | Text. Empty send stays. |
| 2/29 | gender | what's your gender? | Man, Woman, Nonbinary, Other. Clicking Man advances. |
| 3/29 | expectedGender | Who are you looking to date? | Men, Women, Nonbinary, Everyone. Everyone is exclusive. Private. |
| 4/31 | birthday | when's your birthday? | Masked date. Age is what others see. |
| 5/31 | expectedAgeRange | preferred age range | Dual slider. Default 22–30 for the 2000-01-15 birthday. Reachable 18–50. Private. |
| 6/31 | location | Where do you want to date? | Map search, Walk / Transit / Drive, 10 minutes to 2 hours. |
| 7/31 | ethnicity | What's your ethnicity? | Nine origins, multi-select, no custom entry. Private. Back restored White. |
| 8/31 | expectedEthnicity | Any ethnicity preferences? | Same list plus No Preference, which is exclusive. Private. |
| 9/31 | expectedPosition | your ideal match? | Mixed top / bottom / masc / femme / flexible list. Prefer not to say is exclusive. Private. |
| 10/31 | position | how would u describe yourself? | I'm more of a top, I'm more of a bottom, I'm flexible, Prefer not to say. Private. |
| 11/31 | height | How tall are you? | Ruler. Default 5'8" / 173 cm. Next stays disabled until the ruler is touched. |
| 12/31 | heightRange | how tall should your match be? | 168–188 cm shown, plus I don't care about height. Private. The opt-out advanced the card. |
| 13/31 | hobbies | hobbies & interests | Eight categories plus a custom sheet. Maximum 5. |
| 14/35 | cookingVibe | what's ur cooking vibe? | Cooking chips, plus Just getting into it, Down to do this on a date, and Other. |
| 15/35 | cookingFavoritePart | favorite part of cooking | One text line. Placeholder is an example, not a filled value. |
| 16/35 | musicTime | how do u spend time with music? | Music chips with the same two extra chips and Other. |
| 17/35 | musicExperience | a music experience you'd make time for again | One text line. |
| 18/35 | photos | at least 2 photos | File input and a 4-slot grid were visible. The agent did not complete it. The user passed it. |
| 19/34 | preferencesIntro | now let's talk about your preferences | Intro with Next. The step total dropped from 35 to 34. |
| 20/34 | relationshipLooking | What are you looking for? | Five options, including Not sure yet. All five can be on. Private. |
| 21/34 | matchingStyle | how do u want ditto to match u rn? | Four paces. More dates, faster advances. Private. |
| 22/34 | occupation | what do you do for work? | Text. Seen on this non-student path. |
| 23/34 | firstDateBudget | what's ur budget for a first date? | Five budgets. $20–50 advances. Private. |
| 24/34 | hearAbout | how did u hear about us? | Twelve sources plus Other. Not private. Friend advances. |
| 25/34 | dealbreakers | what should Ditto avoid? | Text. Empty Next advances. Private. |
| 26/34 | educationLevel | highest level of education | high school, college degree, graduate degree, prefer not to say. Private. |
| 27/34 | educationImportance | match's education at least yours? | doesn't matter, kinda matters, super important. Private. |
| 28/34 | politics | what's your political vibe? | Six presets plus Other. Private. A preset click advances. |
| 29/34 | politicsImportance | share your politics? | Same three importance options. Private. |
| 30/34 | religion | what's your religion? | Ten presets plus Other. Private. Stays until Next. |
| 31/34 | religionImportance | share your religion? | Same three importance options. Private. |
| 32/34 | firstMessage | first thing your match should know? | Text the match will see. Empty Next stays disabled. |
| 33/34 | datingHelp | dating coach help | Seven options, maximum 5. Next left onboarding. |

Screenshots for the opened cards are in `research/tryditto-original/screenshots/`. The photo card has no screenshot.

## Private answers

The lock explains that preferences with the lock are not shown on the profile and are used for matching. The line "Private. Only used to match you" was on dating target, age range, both ethnicity cards, both position cards, match height, relationship, matching style, first-date budget, dealbreakers, education, education importance, politics, politics importance, religion, and religion importance. It was not on name, gender, birthday, location, own height, hobbies, the hobby follow-ups, the photo prompt, the preferences intro, occupation, referral, the first message, or dating help. Birthday instead says only age is shown to others. The first message says "your match will see this".

## Branches that actually changed the later cards

- The dating-target answer on this Man path inserted two position cards. The ideal-match wording was the mixed list, so this was not the Men-only or Women-only wording.
- Choosing Cooking and Music inserted four follow-up cards. The custom hobby Birdwatching did not insert one.
- `I don't care about height` removed the match-height sliders and left the card.
- A birthday of 15 Jan 2010 opened "You're 16 years old" with "Yes, that's right" and "Edit birthday". Edit was used. That date was not confirmed. 15 Jan 2000 continued without that dialog being seen. 31 Feb 2000 did not continue and showed no error text.

## Multi-select, only what was clicked

Men, Women, and Nonbinary can be on together. Everyone clears them, and a specific option clears Everyone. A selected option can be clicked off.

No Preference and Prefer not to say behave the same way on their own cards: choosing either leaves only that option, and choosing a specific option clears it.

Ethnicity accepts more than one value. Going back restored White.

Hobbies accept four presets at once. Adding Birdwatching as the fifth shows "max 5. deselect one to swap". Gym could not be added as a sixth. Deselecting one removes the message.

Cooking chips accept at least Quick meals and Down to do this on a date together. The other pairs were not clicked.

Relationship accepts all five options at once, including Not sure yet. The fifth shows "max 5. deselect one to swap".

Dating help accepts five of its seven options. The sixth does not stick. Deselecting one clears the max message.

Religion keeps one highlighted option. A second option replaces the first. Clicking the highlighted option again clears it, and Next is then disabled. A custom "research" chip can be pressed without leaving the card, and a preset replaces it.

Politics and education leave the card on the first preset click, so a pair was not held on those cards. A custom politics chip stayed pressed until Center was clicked, and that click left the card.

See `05-multi-select-experiments.json`.

## After the last card

Next at 33/34 opened `https://app.tryditto.com/`. A modal offered "Verify with iMessage" and said a pre-filled text would verify the number and that Ditto would say when the next match is ready. That button was not clicked. Closing the modal left "Ditto is for 18+ users only" and "Please verify your age to continue". The second line is a paragraph, not a button. Opening `/onboarding` again returned to `/`. The missing 34th card was not recovered.

## Not covered

Woman, Nonbinary, Other, the other dating-target wordings, and the Travel, Reading, Gym, Gaming, Movies/TV, and Art follow-ups were not opened. The student path was already closed. The 34th step was never shown. Details are in `07-unverified-branches.md`.

No algorithm, score, or new profile field is proposed from this pass.
