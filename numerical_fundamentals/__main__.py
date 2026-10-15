# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: __main__.py
# ==============================================================================
"""`python -m numerical_fundamentals` opens the product window on this wing."""
import sys

def main() -> None:
    from numerical_fundamentals.gui.main_window import run_application
    sys.exit(run_application())

if __name__ == "__main__":
    main()
