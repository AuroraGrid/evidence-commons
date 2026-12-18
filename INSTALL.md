# Install and run locally

1. Download the named release ZIP and `SHA256SUMS.txt` from the official GitHub release once published. Compare the ZIP digest with the line for that exact filename. On Windows use `Get-FileHash -Algorithm SHA256 <file>` in PowerShell; on macOS use `shasum -a 256 <file>`; on Linux use `sha256sum <file>`. If they differ, stop. Do not substitute GitHub’s auto-generated source archive.
2. Extract the ZIP. Open a terminal in the extracted `evidence-commons-0.3.0` folder. You need Python 3.10 or later and a browser with JavaScript enabled. There are no third-party Python packages to install.
3. Run `python -B -m demo.server --open`. If needed, substitute `python3` on macOS/Linux or `py -3` on Windows. If the browser does not open, copy the printed `http://127.0.0.1:…/` address into it. Use the program on this device only; do not tunnel or host it.
4. Choose one of three fictional exercises, read the evidence, enter your judgment and compare the result. Save the optional JSON report locally before starting a new attempt. Press Ctrl+C in the terminal to stop the server.

Once Python and the browser are installed, the demonstrator works offline. Do not enter real records or personal information.
