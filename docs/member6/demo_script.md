# Member 6 personal demonstration script

Prepared 2026-12-06. Target: approximately 50-60 seconds at 110-120 words/minute.
The spoken text is 105 words, estimated at 52.5-57.3 seconds before pauses.
This is a script and recording plan; no personal video has been recorded here.
Use historical saved evidence, not another test execution just for filming.

## Spoken English and screen plan

| Time | Simple spoken English | Screen to show |
| --- | --- | --- |
| 0-9 s | Hello, I am Member Six. I tested database integrity and the integrated APIs with real PostgreSQL. | tests/test_api_db.py: imports, database_factory, and fixture |
| 9-20 s | My database tests check foreign keys, duplicate keys, and invalid payment values. I also checked the saved records after requests. | test_foreign_keys, test_order_items_composite_primary_key, test_negative_payment_rejected |
| 20-30 s | I found a NUL input problem. Member Four fixed it, and I independently confirmed the fix using unchanged assertions. | docs/member6/bug_report.md: original 500, expected 422, fix commit and closure |
| 30-40 s | I also ran Member Three's transaction tests and checked rollback and concurrent payments in isolated databases. | Pinned M3 tests/test_write_transactions.py: deferred COMMIT failure; M6 tests/test_write_acceptance.py: lock/mixed concurrency |
| 40-52 s | The recorded functional run passed one hundred and thirty-five tests, plus five importer subtests. Five security tests remain pending. | Last lines of saved functional-regression.log: 135 passed, 5 deselected, 5 subtests, 17.72s |
| 52-60 s | Fifteen browser checks passed on this snapshot. Writes used Swagger. Final merged-version acceptance is pending. | Saved 14-order-after.png or 15-analytics-after.png, then submission_checklist.md |

Do not say "all 140 tests passed". Collection was 140; selected top-level passes
were 135. Additional M2 subtests were five. Do not claim that M6 developed the
M4 fix, M3 transaction routes, M2 importer or M5 test suite.

## Exact files to prepare

The local-results paths below belong to the original test machine and are not
part of a Git clone. In the separate handoff ZIP, use
evidence/automation/functional-regression.log and evidence/browser/ for the
same saved result and screenshots. M3's test module comes from the official
pinned source archive, not from M6-authored source. On another computer, open
that module in your own extracted copy instead of reusing a local path pointer.

1. tests/test_api_db.py.
2. tests/test_write_acceptance.py.
3. docs/member6/bug_report.md.
4. Snapshot path from local-results/member6/stage4/source-path.txt, then its
   tests/test_write_transactions.py (M3-authored tests).
5. local-results/member6/stage4/functional-regression.log and
   functional/functional-regression.xml. The former is the terminal output;
   the XML suite's tests=140 includes five subtests and is not 140 top-level passes.
6. docs/member6/submission_checklist.md.
7. Saved browser screenshots in
   local-results/member6/stage5/browser/e5b1ad2e481840e4b550a76c2ef55810/.
   Use 14-order-after.png or 15-analytics-after.png; the temporary DB and servers
   have already been cleaned up, so this is recorded evidence, not a live demo.

## Recording steps on macOS

1. Open these files in VS Code before recording and use readable font size.
   Search for the function names above so each section is ready to display.
2. In a terminal at the M6 repository root, show the existing log without
   invoking pytest:

   ```sh
   tail -n 12 local-results/member6/stage4/functional-regression.log
   ```

   If recording from an extracted handoff ZIP, run the following from its root:

   ```sh
   tail -n 12 evidence/automation/functional-regression.log
   ```

3. Practice once while switching between the prepared tabs. A beginner can use
   the upper end of the 60-second target. Shorten pauses rather than omit the
   excluded-test and final-version limitations. The duration is an estimate,
   not a measured recording result.
4. Press Shift-Command-5, choose a screen area with the code/log visible, then
   start recording. Read the timed text. Stop recording using the menu bar icon.
   Listen once and verify that the terminal result and defect version are legible.
5. Keep the video outside Git unless the group specifically requests otherwise.
   Ask the leader for required filename, format, upload destination and deadline;
   these course requirements have not been supplied. Do not invent them.

The English text is the formal recording content. The accompanying chat explains
its meaning in Chinese. Browser writes used real Swagger controls because the
React app has no review/payment creation forms. Do not present that as a finished
business write UI. If final merged-version acceptance is later completed, update
the last line only after the actual result exists.
The 135-test statement remains a dated historical result unless
superseded by a clearly identified new run; do not accumulate reruns.
