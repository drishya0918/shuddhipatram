# Video script (under 3 minutes)

Record the screen at 1920 × 1080 with your voice. Open these first: the slides (`submission/deck.pdf`), the demo (`.venv\Scripts\python -m http.server 8765 --directory app`, then http://localhost:8765), and a terminal in the project folder.

| Time | Show | Say |
|---|---|---|
| 0:00 | Slide 1 | "This is Shuddhipatram. Patram reads a scanned table, and we work out which numbers you can trust." |
| 0:12 | Slide 2 | "When a total does not match, either the software misread a number, or the paper itself is wrong. Most tools mix these up. On our test pages, the usual repair quietly hid {{hidden_by_rival}} of {{planted}} mistakes that were printed on the paper." |
| 0:35 | Slide 3 | "A table checks itself. If the row and the column both disagree with one number, and Patram reads it the same way every time, the paper is wrong." |
| 0:55 | Demo, "Wrong total found". Click the red number | "Here is a page from our test. This number is marked red. Patram read it five ways, twice with nothing else visible, and always saw the same figure. The sums need a different one. So it goes on the errata sheet, and we do not change it." |
| 1:30 | Demo, "Misreads repaired". Click the blue 458 | "Here Patram's first reading was wrong. The sums and the second looks repaired it." |
| 1:50 | Demo, "Where we fail". Move the slider to the right | "This hard page has mistakes we did not catch. If you want to be safer, move this. Fewer numbers are accepted, and more go to a person." |
| 2:00 | Slide 6 | "On {{s1_pages}} unseen pages we accepted {{accepted_pct}} of the numbers, and {{wrong_pct}} of those were wrong. Patram alone was wrong on {{patram_once_wrong_pct}}. The pages are drawn by us, so real scans will be harder." |
| 2:20 | Terminal: `./scripts/check_proofs.ps1` | "Every decision has a proof file. A separate small program checks them, without our other code." |
| 2:35 | Slide 9 | "It has limits. Patram's own confidence is better than ours at sorting sure numbers from unsure ones, and we want to combine the two. Re-reading does not work on real scans yet." |
| 2:50 | Slide 10 | "The code, the proofs and the demo are all in the repository. Thank you." |

Upload to YouTube as unlisted, then open the link in a private window to check it plays.
