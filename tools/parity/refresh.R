# Public rkalos references for locked-model replay and release extension.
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

pair <- function(series, n, template = NULL, revised = FALSE, monthly_rate = .7, ...) {
    old <- window(series, end = time(series)[n])
    args <- if (is.null(template)) c(modules, list(...)) else list(template = template, ...)
    if (is.null(template)) args$outliers$tcrate <- monthly_rate
    fn <- if (is.null(template)) native_x13_fit_automatic else native_x13_estimated_fit
    fit <- do.call(fn, c(list(series = old), args))
    if (revised) series[20] <- series[20] + 4
    structure <- native_x13_structure(fit)
    if (!is.null(args$control$tcrate) && !identical(structure$tcrate, args$control$tcrate))
        stop("The rkalos reference lost the explicit TC control. Rebuild rkalos before comparing refreshes.")
    refresh <- native_x13_refresh(series, fit)
    stopifnot(identical(refresh$structure, structure), identical(tsp(refresh$adjusted), tsp(series)))
    # Normalize R's one-based positions and preserve vectors of length one.
    if (!is.null(args$control$estimation)) {
        stopifnot(identical(structure$estimation, args$control$estimation))
        structure$estimation[1] <- structure$estimation[1] - 1L
    }
    structure$positions <- I(structure$positions - 1L)
    structure$orders <- as.list(structure$orders)
    structure$outliers <- I(structure$outliers)
    structure$types <- I(structure$types)
    structure$calendar$terms <- I(structure$calendar$terms)
    structure$x11$seasonal <- unname(structure$x11$seasonal)
    domain <- list(start_year = start(series)[1], start_period = start(series)[2],
                   frequency = frequency(series), length = length(series))
    list(series = as.numeric(series), previous = as.numeric(old), args = args,
         expected = list(structure = structure, domain = domain, adjusted = as.numeric(refresh$adjusted),
                         regression = as.list(refresh$regression), arima = lapply(refresh$arima, I)))
}

a <- AirPassengers
q <- UKgas
outliers <- data.frame(type = c("AO", "LS", "TC", "SO"), position = c(15L, 25L, 40L, 73L))
cases <- list(
    monthly_replay = pair(a, 144, "RSA2c"),
    monthly_extend = pair(a, 132, "RSA2c"),
    monthly_revise = pair(a, 132, "RSA1", revised = TRUE),
    quarterly_extend = pair(q, 100, "RSA0"),
    quarterly_revise = pair(window(q, start = c(1960, 2)), 100, "RSA2c", revised = TRUE),
    calendar = pair(a, 144, trading_days = TRUE, easter = TRUE, td_clustering = 8L),
    calendar_extend = pair(a, 131, trading_days = TRUE, easter = TRUE, forecast = -1L),
    drift = pair(q, 108, backcast = 2L, forecast = 3L),
    quarterly_tc = pair(q, 108, backcast = 2L, forecast = 3L, monthly_rate = .5,
        control = list(outliers = data.frame(type = "TC", position = 40L))),
    pseudo = pair(q, 108, backcast = 2L, forecast = 3L, mode = "pseudo_additive"),
    log_additive = pair(a, 144, mode = "log_additive"),
    monthly_outliers = pair(a, 132, "RSA0", control = list(outliers = outliers,
        seasonal = rep("s3x3", 12), trend_length = 13L)),
    quarterly_outliers = pair(q, 100, "RSA0", control = list(outliers = outliers,
        seasonal = rep("s3x3", 4), trend_length = 5L)),
    sigma = pair(a, 144, "RSA0", control = list(calendar_sigma = "select", sigma_groups = rep(1:2, 6))),
    exclude = pair(a, 132, "RSA0", control = list(exclude_forecasts = TRUE)),
    nonseasonal = pair(a, 144, "RSA0", control = list(seasonal_component = FALSE)))

# Select on the same initial sample for all three releases. The automatic
# outlier module deliberately specifies a different monthly rate.
for (label in c("monthly", "quarterly")) {
    series <- if (label == "monthly") a else q
    n <- length(series) - frequency(series)
    initial <- window(series, end = time(series)[n])
    for (route in c("estimated", "automatic")) {
        template <- if (route == "estimated") "RSA0" else NULL
        for (rate in c(.5, .9)) {
            control <- list(outliers = data.frame(type = "TC", position = 40L), tcrate = rate)
            for (release in c("replay", "revise", "extend")) {
                name <- paste("tc", label, route, rate * 10, release, sep = "_")
                data <- if (release == "extend") series else initial
                cases[[name]] <- pair(data, n, template, revised = release == "revise",
                                      monthly_rate = .8, control = control)
            }
        }
    }
}
args <- commandArgs(TRUE)
if (!length(args) || length(args) > 2L || (length(args) == 2L && args[2] != "--fixed"))
    stop("Usage: Rscript refresh.R file.json [--fixed]")
if (length(args) == 2L) {
    for (route in c("estimated", "automatic")) {
        template <- if (route == "estimated") "RSA0" else NULL
        for (restriction in c("both", "first")) {
            fixed <- c(-.5, if (restriction == "both") -.5 else NA_real_)
            control <- list(orders = c(0L, 1L, 1L, 0L, 1L, 1L), fixed_coefficients = fixed)
            for (release in c("replay", "extend")) {
                name <- paste("fixed", route, restriction, release, sep = "_")
                n <- if (release == "replay") length(a) else length(a) - 12L
                entry <- pair(a, n, template, control = control)
                if (!identical(entry$expected$structure$fixed_coefficients, fixed))
                    stop("The rkalos reference lost the fixed coefficients. Rebuild rkalos before comparing.")
                cases[[name]] <- entry
            }
        }
        n <- length(a) - 12L
        initial <- window(a, end = time(a)[n])
        for (span in c("early", "late")) {
            control <- list(orders = c(0L, 1L, 1L, 0L, 1L, 1L),
                            estimation = if (span == "early") c(1L, 120L) else c(49L, n))
            if (span == "late") control$fixed_coefficients <- c(-.5, NA_real_)
            for (release in c("replay", "extend")) {
                name <- paste("window", route, span, release, sep = "_")
                data <- if (release == "extend") a else initial
                cases[[name]] <- pair(data, n, template, control = control)
            }
        }
    }
}
jsonlite::write_json(list(core = core_version(), cases = cases), args[1], digits = 17, auto_unbox = TRUE, na = "string")
