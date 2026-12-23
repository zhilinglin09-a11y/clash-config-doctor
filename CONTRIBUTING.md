# Contributing

Thanks for helping improve Clash Config Doctor.

1. Fork the repository and create a branch.
2. Make your change. The project uses only the Python standard library;
   please keep it dependency-free.
3. Add or update a test in `tests/` for any behaviour change.
4. Run the tests: `python -m unittest discover -s tests -v`
5. Open a pull request describing the config mistake your change catches.

Bug reports are most useful with a minimal config snippet that reproduces
the problem. Please remove real server addresses, UUIDs, and passwords from
anything you paste into an issue.
