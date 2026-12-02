# Contributing

Small, careful changes are welcome.

- Change a workflow in `workflows/NN-name/WORKFLOW.md`, then run `python3 tools/build_instructions.py`. Never edit the generated files in `.claude`, `.agents` or `.cursor` by hand, because the tests compare them with the generator.
- Change the sample data only through `tools/make_sample_data.py`, then run it. Keep it made up. No real names, companies or addresses.
- Standard library Python only, and it must run on Python 3.9.
- Run `python3 -m unittest discover -s tests` before you open a pull request. Every test must pass. Do not change a test to make it pass: fix the code.
- No dashes (em dash, en dash) in any text. Plain words, short sentences.
- No claims about time or money saved by AI, and no invented statistics.
