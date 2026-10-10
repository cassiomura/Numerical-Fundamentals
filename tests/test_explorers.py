# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_explorers.py
# ==============================================================================
"""The factors a laboratory shows are the ones the core computes."""

def test_pa_equals_lu_after_every_stage_and_the_end_is_the_core():
    import numpy as np

    from numerical_fundamentals import linear_systems
    from numerical_fundamentals.explorers.linear_systems_pages import packed_factors
    A = np.array([[4.0, 2, 3], [4, 3, 1], [2, 5, 1]])
    history = linear_systems.triangularize(A, np.array([9.0, 8, 8]), "partial")[1]
    for stage in range(len(history)):
        P, L, U, order = packed_factors(history, stage)
        assert np.allclose(P @ A, L @ U, rtol=0, atol=1e-14), stage
    core = linear_systems.lu_decomposition(A)
    for ours, theirs in zip(packed_factors(history, len(history) - 1)[:3], core, strict=True):
        assert np.array_equal(ours, theirs)
    assert packed_factors(history, 2)[3] == [0, 2, 1]                 # rows 2 and 3 exchanged at stage 2
