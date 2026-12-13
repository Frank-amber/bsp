# Contributing to bsp

Thank you for considering contributing to `bsp`!

## Development Workflow

1. Fork the repository and create a feature branch from `main`.
2. Keep Python modules free of third-party runtime dependencies unless strictly justified.
3. Keep C99 modules warning-free under `-Wall -Wextra -Wpedantic` with zero dynamic memory allocation (`malloc`/`free`).
4. Add unit tests for every new feature or bug fix:
   - Python tests: `PYTHONPATH=src python -m unittest discover -s tests -v`
   - C99 tests: `cmake -S c_bsp -B c_bsp/build && cmake --build c_bsp/build && ctest --test-dir c_bsp/build --output-on-failure`
5. Open a Pull Request describing the motivation, changes, and verification steps.
