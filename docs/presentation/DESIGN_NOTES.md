# Presentation design notes

These are the rules behind the lean redesign of `C_20251SEN120_Patrick_TrueKm_presentation.pptx` (built by `make_presentation.py`). Each rule links to the page it comes from. Only pages that were actually read are linked.

> The final submitted deck is the student's own edited version (`C_20251SEN120_Patrick_TrueKm_presentation.pptx`). `make_presentation.py` now writes only `generated/TrueKm_generated_deck.pptx`.

## Rules

1. **Pass the glance test: about 3 seconds per slide.** Duarte says: "Every slide should pass the glance test: if your audience can't get the point in about three seconds, the slide is doing too much." The same post says to keep the script in the speaker notes rather than going through content "bullet by exhausting bullet", and to give the audience "the three that matter" [duarte.com](https://www.duarte.com/blog/top-5-presentation-mistakes-everyone-makes/).
2. **One idea per slide.** Duarte's Slide:ology training names "one slide carries five ideas" as a common failure. When a slide holds everything, "the audience reads instead of listening." The fix is to "find the one idea a slide needs to make" and simplify what competes with it [duarte.com](https://www.duarte.com/training/presentation-design-training/).
3. **The title is the takeaway, written as a sentence.** An action title is "the most important point of the slide, formulated as a short, simple sentence". It should be "under 15 words and never longer than two lines", and if the message will not fit, the slide should be split rather than the font shrunk. Reading only the titles should tell the whole story [slideworks.io](https://www.slideworks.io/resources/how-to-write-action-titles-like-mckinsey). Every word on the slide also needs a job: "Each bit of text has a job" [storytellingwithdata.com](https://www.storytellingwithdata.com/blog/the-right-words-make-the-slide).
4. **Little text, short lines, large type.** Microsoft's guidance: "Use bullets or short sentences, and try to keep each to one line", and "avoid using font sizes smaller than 18 pt". It also says the text should be "a cue for the presenter rather than the full message for the audience" [support.microsoft.com](https://support.microsoft.com/en-us/office/tips-for-creating-and-delivering-an-effective-presentation-f43156b0-20d2-4c51-8345-0c337cefb88b).
5. **Ten slides, about twenty minutes, big fonts.** Kawasaki's 10/20/30 rule: "ten slides, last no more than twenty minutes, and contain no font smaller than thirty points" [guykawasaki.com](https://guykawasaki.com/the_102030_rule/).
6. **White space and consistency.** "White space is to slide design as pausing is to persuasive presentation delivery: Necessary for breathing room and audience comprehension". Keep one colour scheme and "maintain a sense of overall consistency to avoid a chaotic or busy look" [duarte.com](https://www.duarte.com/blog/ultimate-guide-to-contrast/).
7. **Align everything to the same guides.** Keynote's alignment guides snap objects to shared edges and centres and keep them "placed equally apart in a line". The deck follows the same idea with fixed margins and one grid [support.apple.com](https://support.apple.com/guide/keynote/use-alignment-guides-tan738df74cb/mac).

## How the deck applies them

| Rule | In the deck |
|---|---|
| Glance test, one idea | Each slide is carried by one visual: a big number, the flow, the ERD, the BPMN diagram, the package box, the rule table, the app screenshot or the pipeline figure. Body text is at most about 30 words, with at most 3 short points. |
| Action titles | Every content title is a full sentence of 12 to 15 words, on at most 2 lines (28 pt). |
| Detail in the notes | Every slide has a speaker script of 60 to 120 words containing the facts that were removed from the slide. |
| Type size | Body text and points are 18 to 22 pt. Big numbers are 32 to 88 pt. Only source lines and image captions are smaller (12 pt). Kawasaki's 30 pt minimum is used for titles and numbers, not for body text. Microsoft's 18 pt minimum is the floor for body text. |
| Ten slides | 10 slides, in the order Phase VII Task 5 requires. |
| White space, consistency | White slides with 0.8 in side margins, the same title position on every slide, one short navy rule under the title, and navy as the only accent. Status colours (teal, amber, red) appear only on a few words. |
| Minimal footer | A small logo at bottom left and the page number at bottom right. Nothing else. |
| Dense tables removed | Only slide 7 keeps a table (3 rows: weekday, weekend, holiday). The earlier tables (solution steps, subprograms, challenges) became a flow, a package box and speaker notes. |

`make_presentation.py` counts the body words (excluding the title and footer) and the notes words. It stops if any content slide has more than 30 body words, or if any notes fall outside 60 to 120 words.

## Pages tried but not used

The old Duarte "glance test" URL (`duarte.com/resources/blog/the-glance-test/`) returned 404. A slidescience.co page on action titles returned 403. An analystacademy.com page redirected to an unrelated site. The Google Slides help page that was fetched (`support.google.com/docs/answer/1696717`) lists keyboard shortcuts only, so Google is not cited.
