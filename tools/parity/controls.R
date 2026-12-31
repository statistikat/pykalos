# Public rkalos reference fits for tools/parity/controls.py.
# Rscript --vanilla tools/parity/controls.R /tmp/controls.json
library(rkalos)

modules <- list(
    transform = list(aicc = -2),
    automodel = list(max_d = 2L, max_bd = 1L, ub1 = 1/1.0309278350515465,
        ub2 = 1/1.1363636363636365, cancel = .1, precision = 1e-7,
        models_count = 5L, max_p = 2L, max_q = 2L, max_bp = 1L, max_bq = 1L,
        balanced = FALSE, mixed = TRUE, accept_white_noise = FALSE, eps = 1e-7),
    outliers = list(used = TRUE, types = c("AO", "LS", "TC"), max_round = 30L,
        max_outliers = 30L, tcrate = .7),
    ami = list(precision = 1e-7, mean_precision = 1e-5, va = 0, reduce_va = .14286,
        ljung_box_limit = .95, check_mu = TRUE, accept_airline = FALSE, ur_limit = .95),
    regression = list(mean_test_initial = 1.96, mean_test_final = 1, tsig = 1))

dated_columns <- function(x) {
    lapply(names(x), function(name) {
        v <- x[[name]]
        list(name = name, start = as.integer(start(v)), values = as.numeric(v))
    })
}

# Preserve matrix rows, including the missing covariance of fixed terms.
plain <- function(x) {
    if (is.matrix(x)) return(unname(x))
    if (is.list(x)) return(lapply(x, plain))
    if (is.factor(x)) return(as.character(x))
    as.vector(x)
}

reference <- function(method, scenario, series, td, user, weak, extra) {
    n <- length(series)
    f <- as.integer(frequency(series))
    seats <- method == "tramoseats"
    auto <- method == "x13_automatic"
    fun <- switch(method, tramoseats = native_tramoseats_fit,
                  x13_estimated = native_x13_estimated_fit, x13_automatic = native_x13_fit_automatic)
    test <- "None"
    control <- list()
    if (scenario %in% c("select", "drop")) {
        test <- if (seats) "Joint_F" else "Add"
        if (scenario == "drop") {
            # Keep all three strong signals as user effects and test a weak one.
            user <- c(td, user)
            td <- list(weak = weak)
        }
    } else if (scenario == "mixed") {
        user$extra <- extra
        control <- list(user_effects = c("Trend", "Irregular"), user_coefficients = c(0, .5),
                        outliers = data.frame(type = c("AO", "TC"), position = c(10L, 31L),
                                              coefficient = c(0, 3)))
    } else if (scenario == "span") {
        control <- list(estimation = c(f + 1L, n - f), detection = integer(),
                        orders = c(0L, 1L, 1L, 0L, 1L, 1L), transform = "none")
    }
    args <- list(series = series, td = td, user = user, td_test = test)
    horizons <- list(backcast = 2L, forecast = f)
    if (method == "x13_estimated") control <- c(control, horizons) else args <- c(args, horizons)
    if (auto) args <- c(args, modules) else args$template <- "RSA0"
    if (length(control)) args$control <- control
    fit <- do.call(fun, args)
    ext <- fit$external_regression
    stopifnot(fit$status == (if (seats) "ok" else "available"),
              fit$effective_backcast == 2L, fit$effective_forecast == f,
              identical(ext$table$name, c(if (scenario != "drop") names(td), names(user))),
              is.null(ext$joint) == (scenario == "drop"),
              length(fit$series_forecast_stdev) == f)
    tests <- c("combined_seasonality", "td.ftest.sa", "td.ftest.i", if (seats) "seats_wk")
    stopifnot(all(tests %in% names(fit$diagnostics)))
    exact <- fit[c("status", "effective_backcast", "effective_forecast", "likelihood",
                   "series_forecast_stdev", "series_forecast_stdev_status")]
    exact$residuals <- fit$residuals
    exact$residual_start <- as.integer(start(fit$residuals$tsres))
    exact$diagnostics <- fit$diagnostics[tests]
    exact$external <- list(name = ext$table$name, type = ext$table$type, value = ext$table$value,
                           df = ext$df, log = ext$log, effects = ext$effects)
    exact$regression_covariance <- fit$regression_covariance
    exact$external$covariance <- ext$covariance
    exact$external$stde <- ext$table$stde
    exact$external$t <- ext$table$t
    effects <- list(adjusted_input = ext$adjusted_input)
    inference <- list(pvalue = ext$table$pvalue, joint = if (!is.null(ext$joint)) as.list(ext$joint))
    if (seats) {
        exact$model <- fit$model[c("orders", "parameters", "log", "mean_correction", "mean_coefficient")]
        exact$model$orders <- as.list(exact$model$orders)
        exact$initial <- fit$initial
        exact$final <- fit$final
        # R restores deterministic effects with matrix products and exp().
        effects <- c(effects, fit[c("merged", "finalSA", "finalTrend", "finalIrregular",
                                           "finalSeasonal", "calendar_effect", "calendar_effect_forecast")])
    } else {
        exact$model <- fit$model[c("p", "d", "q", "bp", "bd", "bq", "mean", "log", "coefficients")]
        exact$preadjustment <- fit$preadjustment$tables
        exact$finals <- fit$finals$tables
        exact <- c(exact, fit[c("finalSA", "finalTrend", "finalIrregular")])
    }

    # Translate dates and index conventions only. Python consumes the very
    # same binary64 observations and regressor columns rather than another RNG.
    args$series <- as.numeric(series)
    args$td <- dated_columns(td)
    args$user <- dated_columns(user)
    args$frequency <- f
    if (auto) {
        args$first_year <- as.integer(start(series)[1])
        args$start_period <- as.integer(start(series)[2])
    } else {
        args$start_year <- as.integer(start(series)[1])
        args$start_month <- as.integer(start(series)[2])
    }
    if (scenario == "mixed") args$control$outliers$position <- control$outliers$position - 1L
    if (scenario == "span") args$control$estimation[1] <- control$estimation[1] - 1L
    list(method = method, args = args, exact = plain(exact),
         effects = plain(effects), inference = plain(inference))
}

# Same series and random draws as rkalos/tests/suite/test-external-trading-days.R.
set.seed(419)
cases <- list()
for (f in c(4L, 12L)) {
    n <- 14L * f
    x <- matrix(rnorm(2L * (n + 2L * f)), ncol = 2L)
    campaign <- rnorm(n + 2L * f)
    baseline <- 250 + seq_len(n) / f + 10 * sin(2 * pi * seq_len(n) / f)
    series <- ts(baseline + 16 * x[seq_len(n), 1] - 8 * x[seq_len(n), 2] +
                 5 * campaign[seq_len(n)] + rnorm(n), start = 2000, frequency = f)
    dated <- function(v) ts(c(1, 2, v), start = c(1999L, f - 1L), frequency = f)
    td <- list(work = dated(x[, 1]), holiday = dated(x[, 2]))
    user <- list(campaign = dated(campaign))
    # Partial domain coverage outside the observations means zero effect.
    weak <- ts(as.numeric(seq_len(n) %% 5L == 1L), start = 2000, frequency = f)
    extra <- ts(as.numeric(seq_len(n) %% 11L == 1L), start = 2000, frequency = f)
    for (method in c("tramoseats", "x13_estimated", "x13_automatic")) {
        for (scenario in c("retain", "select", "drop", "mixed", "span")) {
            name <- paste(method, f, scenario, sep = "_")
            cases[[name]] <- reference(method, scenario, series, td, user, weak, extra)
        }
    }
}
stopifnot(length(cases) == 30L)
jsonlite::write_json(list(core = core_version(), cases = cases), commandArgs(TRUE)[1],
                     digits = 17, auto_unbox = TRUE, na = "null", null = "null")
