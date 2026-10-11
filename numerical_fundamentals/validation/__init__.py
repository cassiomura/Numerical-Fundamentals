# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: validation
# ==============================================================================
"""
The validation of the numerical cores against the book and against NumPy and SciPy. The window never imports this
package: it is used by the tests and by scripts.

    cases/<chapter>/<CASE>/case.toml      a worked example: the problem, the method, the answer key and a note
    cases.py                              reads and checks those files (expressions.py parses their functions,
                                          problems.py holds the data of each kind of problem)
    records/                              runs the core of a case and keeps what a check needs (results.py): the
                                          book's table, the stop reason, the hypotheses, the error bounds
    analysis.py                           runs a case and compares it with its answer key and its note
    library.py                            the same case solved by the NumPy or SciPy routine that does the same job
    convergence.py                        the observed order of convergence of a sequence of iterates
"""
