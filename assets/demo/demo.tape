# VHS tape for the README demo GIF.  https://github.com/charmbracelet/vhs
# Run from the repo root:
#   (the tape runs assets/demo/setup_demo.py itself, hidden)
#   vhs assets/demo/demo.tape
Output assets/demo/demo.gif

Set Shell "bash"
Set FontSize 18
Set FontFamily "Noto Sans Mono CJK TC"
Set Width 1100
Set Height 560
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 40ms

Hide
Type "python assets/demo/setup_demo.py /tmp/plk_demo >/dev/null && cd /tmp/plk_demo && export PS1='$ ' && clear"
Enter
Sleep 3s
Show

Type "# The PDF text actually says:"
Enter
Type "grep -h BLEU papers/*/ai_readable/*/*.md"
Enter
Sleep 2.5s

Type "# An AI agent writes a card with a made-up quote..."
Enter
Type "grep -A2 -- '- v:' fake_claim.yaml"
Enter
Sleep 2.5s

Type "plk cards fake_claim.yaml --ingest papers/triage/ingest_b1.tsv"
Enter
Sleep 3.5s

Type "clear"
Enter
Type "# Same card, with the real verbatim quote:"
Enter
Type "plk cards real_claim.yaml --ingest papers/triage/ingest_b1.tsv"
Enter
Sleep 3s

Type "plk check papers/triage/core_tags.tsv --sample 0 | head -3"
Enter
Sleep 4s
