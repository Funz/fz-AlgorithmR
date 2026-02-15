#!/usr/bin/env python3
"""
Test suite for fz-AlgorithmR plugin.

These tests verify:
1. Algorithm R file structure and metadata
2. Algorithm loading via rpy2 / fz plugin system
3. Algorithm execution (initial design, next design, analysis)
4. Integration with fzd (if fz + model are available)

Requirements:
    - R must be installed on the system
    - rpy2 Python package: pip install rpy2
    - fz framework: pip install git+https://github.com/Funz/fz.git
"""

import os
import sys
import re


def test_algorithm_file_exists():
    """Test that the algorithm R file exists in .fz/algorithms/."""
    print("Testing algorithm file exists...")

    algo_file = ".fz/algorithms/AlgorithmR.R"
    print(f"  Checking {algo_file}...", end=" ")
    assert os.path.exists(algo_file), f"File not found: {algo_file}"
    print("✓")

    print("  Algorithm file present!\n")


def test_algorithm_metadata():
    """Test that the algorithm R file has valid metadata headers."""
    print("Testing algorithm metadata...")

    algo_file = ".fz/algorithms/AlgorithmR.R"

    with open(algo_file, "r") as f:
        content = f.read()

    # Check for required metadata headers
    required_headers = ["#title:", "#type:"]
    optional_headers = ["#author:", "#options:", "#require:"]

    for header in required_headers:
        print(f"  Checking {header}...", end=" ")
        assert header in content, f"Missing required header '{header}' in {algo_file}"
        print("✓")

    for header in optional_headers:
        print(f"  Checking {header}...", end=" ")
        if header in content:
            print("✓")
        else:
            print("(optional, not present)")

    print("  Metadata valid!\n")


def test_algorithm_r_structure():
    """Test that the R algorithm file has the required S3 class and methods."""
    print("Testing R algorithm structure...")

    algo_file = ".fz/algorithms/AlgorithmR.R"

    with open(algo_file, "r") as f:
        content = f.read()

    # Check for S3 constructor function
    # Look for a function definition that returns an S3 class
    print("  Checking for S3 constructor...", end=" ")
    constructor_pattern = r'(\w+)\s*<-\s*function\s*\('
    constructors = re.findall(constructor_pattern, content)
    # Filter for likely constructors (starts with uppercase, not a method)
    class_constructors = [
        c for c in constructors
        if c[0].isupper() and '.' not in c
        and c not in ('UseMethod', 'TRUE', 'FALSE', 'NULL')
    ]
    assert len(class_constructors) >= 1, \
        f"No S3 constructor found. Expected a function like MyAlgorithm <- function(...)"
    constructor_name = class_constructors[0]
    print(f"✓ (found: {constructor_name})")

    # Check for class assignment
    print("  Checking for class() assignment...", end=" ")
    assert f'class(obj) <- "{constructor_name}"' in content or \
           f"class(obj) <- '{constructor_name}'" in content, \
        f"Missing class assignment: class(obj) <- \"{constructor_name}\""
    print("✓")

    # Check for required S3 methods
    required_methods = ["get_initial_design", "get_next_design", "get_analysis"]
    for method in required_methods:
        method_name = f"{method}.{constructor_name}"
        print(f"  Checking method {method_name}()...", end=" ")
        assert method_name in content, f"Missing required S3 method '{method_name}'"
        print("✓")

    # Check for optional method
    optional_method = f"get_analysis_tmp.{constructor_name}"
    print(f"  Checking method {optional_method}()...", end=" ")
    if optional_method in content:
        print("✓")
    else:
        print("(optional, not present)")

    print("  R structure valid!\n")


def test_algorithm_r_loading():
    """Test loading the R algorithm via rpy2."""
    print("Testing R algorithm loading via rpy2...")

    try:
        from rpy2 import robjects
    except ImportError:
        print("  rpy2 not installed - skipping R loading tests")
        print("  (Install with: pip install rpy2)")
        print("  (R must also be installed on your system)\n")
        return

    algo_file = ".fz/algorithms/AlgorithmR.R"

    # Source the R file
    print("  Sourcing R file...", end=" ")
    try:
        robjects.r.source(algo_file)
        print("✓")
    except Exception as e:
        assert False, f"Failed to source R file: {e}"

    # Check that the constructor is available
    print("  Checking constructor function...", end=" ")
    r_globals = robjects.globalenv
    constructor_name = "AlgorithmR"
    assert constructor_name in r_globals, f"Constructor '{constructor_name}' not found in R environment"
    print("✓")

    # Instantiate with default options
    print("  Instantiating with defaults...", end=" ")
    r_instance = robjects.r[constructor_name]()
    assert r_instance is not None
    r_class = robjects.r['class'](r_instance)[0]
    assert r_class == constructor_name, f"Expected class '{constructor_name}', got '{r_class}'"
    print(f"✓ (class: {r_class})")

    # Instantiate with custom options
    print("  Instantiating with custom options...", end=" ")
    r_instance = robjects.r[constructor_name](nvalues=5, seed=123)
    assert r_instance is not None
    print("✓")

    print("  R algorithm loading works!\n")


def test_algorithm_r_execution():
    """Test running the R algorithm through its full lifecycle via rpy2."""
    print("Testing R algorithm execution via rpy2...")

    try:
        from rpy2 import robjects
        from rpy2.robjects import vectors
    except ImportError:
        print("  rpy2 not installed - skipping R execution tests")
        print("  (Install with: pip install rpy2)\n")
        return

    algo_file = ".fz/algorithms/AlgorithmR.R"
    robjects.r.source(algo_file)
    r_globals = robjects.globalenv

    # Instantiate
    r_instance = robjects.r["AlgorithmR"](nvalues=5, seed=42)

    # Define input variables as R named list
    r_input_vars = robjects.r('list(x = c(0.0, 10.0), y = c(-5.0, 5.0))')
    r_output_vars = robjects.StrVector(["result"])

    # Test get_initial_design
    print("  Testing get_initial_design()...", end=" ")
    r_design = r_globals['get_initial_design'](r_instance, r_input_vars, r_output_vars)
    assert r_design is not None
    n_points = len(r_design)
    assert n_points > 0, "get_initial_design must return at least one point"
    print(f"✓ ({n_points} points)")

    # Convert R design to Python for evaluation
    design = []
    for i in range(n_points):
        point = {}
        r_point = r_design[i]
        for name in r_point.names:
            point[name] = r_point.rx2(name)[0]
        design.append(point)

    # Simulate outputs
    import math
    outputs = [math.sin(p["x"]) + p["y"] ** 2 for p in design]

    # Convert outputs to R
    r_Y = robjects.FloatVector(outputs)

    # Test get_next_design
    print("  Testing get_next_design()...", end=" ")
    r_next = r_globals['get_next_design'](r_instance, r_design, r_Y)
    assert r_next is not None
    print(f"✓ ({len(r_next)} next points)")

    # Test get_analysis
    print("  Testing get_analysis()...", end=" ")
    r_analysis = r_globals['get_analysis'](r_instance, r_design, r_Y)
    assert r_analysis is not None

    # Check that result has 'text' or 'data'
    analysis_names = list(r_analysis.names) if r_analysis.names else []
    assert "text" in analysis_names or "data" in analysis_names, \
        "get_analysis must return a list with 'text' or 'data'"
    print("✓")

    if "text" in analysis_names:
        text = r_analysis.rx2("text")[0]
        print(f"    Analysis text preview: {text[:80]}...")

    # Test get_analysis_tmp (optional)
    if 'get_analysis_tmp' in [str(x) for x in robjects.r('ls()')]:
        print("  Testing get_analysis_tmp()...", end=" ")
        r_tmp = r_globals['get_analysis_tmp'](r_instance, r_design, r_Y)
        if r_tmp is not None:
            print("✓")
        else:
            print("✓ (returned NULL)")

    # Test with NA values in outputs (simulating failed evaluations)
    print("  Testing with failed evaluations (NA in outputs)...", end=" ")
    outputs_with_na = list(outputs)
    if len(outputs_with_na) > 1:
        outputs_with_na[0] = None
    r_Y_na = robjects.r('c')(
        *[robjects.NA_Real if v is None else v for v in outputs_with_na]
    )
    r_analysis_na = r_globals['get_analysis'](r_instance, r_design, r_Y_na)
    assert r_analysis_na is not None
    print("✓")

    print("  R algorithm execution works!\n")


def test_with_fz_loading():
    """Test loading the R algorithm via fz plugin system."""
    print("Testing fz plugin system integration...")

    try:
        from fz.algorithms import load_algorithm
        print("  fz.algorithms module found ✓")
    except ImportError:
        print("  fz module not installed - skipping fz integration tests")
        print("  (Install with: pip install git+https://github.com/Funz/fz.git)\n")
        return

    try:
        import rpy2
        print("  rpy2 module found ✓")
    except ImportError:
        print("  rpy2 not installed - skipping fz+R integration tests")
        print("  (Install with: pip install rpy2)\n")
        return

    # Test loading by direct path
    print("  Testing load_algorithm() with direct path...", end=" ")
    algo = load_algorithm(".fz/algorithms/AlgorithmR.R", nvalues=5, seed=42)
    assert algo is not None
    print("✓")

    # Test basic execution through fz
    design = algo.get_initial_design({"x": (0.0, 10.0)}, ["result"])
    assert len(design) == 5
    print(f"  Algorithm returned {len(design)} initial points ✓")

    print("  fz plugin integration works!\n")


def main():
    """Run all tests."""
    print("=" * 70)
    print("fz-AlgorithmR Plugin Test Suite")
    print("=" * 70)
    print()

    # Change to repository root if needed
    if not os.path.exists(".fz"):
        if os.path.exists("../fz-AlgorithmR/.fz"):
            os.chdir("../fz-AlgorithmR")
        else:
            print("Error: Could not find .fz directory")
            print("Please run this script from the fz-AlgorithmR repository root")
            return 1

    try:
        test_algorithm_file_exists()
        test_algorithm_metadata()
        test_algorithm_r_structure()
        test_algorithm_r_loading()
        test_algorithm_r_execution()
        test_with_fz_loading()

        print("=" * 70)
        print("All tests passed! ✓")
        print("=" * 70)
        return 0

    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
