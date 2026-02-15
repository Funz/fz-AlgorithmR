#title: Random Sampling Algorithm (R Template)
#author: Funz Contributors
#type: sampling
#options: nvalues=10;seed=42

# Template algorithm for fz plugin system (R version).
#
# This is a minimal algorithm that performs random sampling.
# Customize it to implement your own algorithm.
#
# Algorithm Interface (S3 methods):
#   Constructor(**options): Create S3 object with algorithm-specific options
#   get_initial_design(obj, input_variables, output_variables): Return initial design of experiments
#   get_next_design(obj, X, Y): Return next design based on previous results, or list() when finished
#   get_analysis(obj, X, Y): Return analysis results as a named list
#   get_analysis_tmp(obj, X, Y): [OPTIONAL] Return intermediate analysis at each iteration

# Constructor for AlgorithmR S3 class
AlgorithmR <- function(...) {
  opts <- list(...)

  obj <- list(
    options = list(
      nvalues = as.integer(
        ifelse(is.null(opts$nvalues), 10, opts$nvalues)
      ),
      seed = as.integer(
        ifelse(is.null(opts$seed), 42, opts$seed)
      )
    )
  )

  # Set random seed
  set.seed(obj$options$seed)

  # Set S3 class
  class(obj) <- "AlgorithmR"

  return(obj)
}

# Generic function definitions (if not already defined)
if (!exists("get_initial_design")) {
  get_initial_design <- function(obj, ...) UseMethod("get_initial_design")
}

if (!exists("get_next_design")) {
  get_next_design <- function(obj, ...) UseMethod("get_next_design")
}

if (!exists("get_analysis")) {
  get_analysis <- function(obj, ...) UseMethod("get_analysis")
}

if (!exists("get_analysis_tmp")) {
  get_analysis_tmp <- function(obj, ...) UseMethod("get_analysis_tmp")
}


# Method: get_initial_design
#
# Generate initial design of experiments.
#
# Args:
#   obj: AlgorithmR S3 object
#   input_variables: Named list of bounds, e.g. list(x = c(0, 1), y = c(-5, 5))
#   output_variables: Character vector of output variable names
#
# Returns:
#   List of named lists, each representing one point to evaluate
#   e.g. list(list(x = 0.5, y = 0.0), list(x = 0.7, y = 2.3))
get_initial_design.AlgorithmR <- function(obj, input_variables, output_variables) {
  samples <- list()

  for (i in seq_len(obj$options$nvalues)) {
    sample <- list()
    for (var_name in names(input_variables)) {
      bounds <- input_variables[[var_name]]
      sample[[var_name]] <- runif(1, min = bounds[1], max = bounds[2])
    }
    samples[[i]] <- sample
  }

  return(samples)
}


# Method: get_next_design
#
# Generate next design based on previous results.
#
# For this one-shot algorithm, always returns list() (finished).
# For iterative algorithms, return new points to evaluate,
# or list() when converged.
#
# Args:
#   obj: AlgorithmR S3 object
#   X: List of named lists (previous input combinations)
#   Y: List of output values (may contain NULL for failed cases)
#
# Returns:
#   List of named lists (next points to evaluate), or list() if finished
get_next_design.AlgorithmR <- function(obj, X, Y) {
  return(list())  # One-shot algorithm: no further iterations
}


# Method: get_analysis
#
# Return final analysis results.
#
# Args:
#   obj: AlgorithmR S3 object
#   X: List of named lists (all evaluated input combinations)
#   Y: List of output values (may contain NULL for failed cases)
#
# Returns:
#   Named list with analysis information. Common keys:
#     'text': Human-readable summary string
#     'data': Named list with numerical results
#     'html': Optional HTML output
get_analysis.AlgorithmR <- function(obj, X, Y) {
  # Filter out NULL/NA values
  valid_mask <- !sapply(Y, is.null) & !is.na(Y)
  Y_valid <- unlist(Y[valid_mask])

  if (length(Y_valid) == 0) {
    return(list(
      text = "No valid results",
      data = list(samples = length(Y), valid_samples = 0)
    ))
  }

  best_idx <- which.min(Y_valid)
  worst_idx <- which.max(Y_valid)
  mean_output <- mean(Y_valid)

  # Get corresponding input points
  X_valid <- X[valid_mask]
  best_input <- X_valid[[best_idx]]
  worst_input <- X_valid[[worst_idx]]

  result_text <- sprintf(
"Random Sampling Results (R):
  Total samples: %d
  Valid samples: %d
  Best output: %.6g
  Worst output: %.6g
  Mean output: %.6g
",
    length(Y),
    length(Y_valid),
    Y_valid[best_idx],
    Y_valid[worst_idx],
    mean_output
  )

  return(list(
    text = result_text,
    data = list(
      samples = length(Y),
      valid_samples = length(Y_valid),
      best_output = Y_valid[best_idx],
      best_input = best_input,
      worst_output = Y_valid[worst_idx],
      mean_output = mean_output
    )
  ))
}


# Method: get_analysis_tmp
#
# [OPTIONAL] Return intermediate analysis at each iteration.
#
# Called after each batch of evaluations to show progress.
# If this method is not present, no intermediate results are displayed.
#
# Args:
#   obj: AlgorithmR S3 object
#   X: List of named lists (all evaluated inputs so far)
#   Y: List of outputs so far (may contain NULL)
#
# Returns:
#   Named list with intermediate analysis information
get_analysis_tmp.AlgorithmR <- function(obj, X, Y) {
  valid_count <- sum(!sapply(Y, is.null) & !is.na(Y))

  return(list(
    text = sprintf("  Progress: %d/%d valid samples collected", valid_count, length(Y)),
    data = list(valid_samples = valid_count, total_samples = length(Y))
  ))
}
