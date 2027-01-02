# Generate independent public-API results from the installed rkalos.
library(rkalos)
library(jsonlite)
a <- AirPassengers
x <- a
x[c(11, 60)] <- NA_real_
ref <- list()
run <- function(name, ...) {
    ref[[name]] <<- getExportedValue("rkalos", name)(...)
    ref[[name]]
}
invisible(run("capabilities"))
invisible(run("core_version"))
prepared <- run("prepare_inputs", x, transformation="log")
fixed <- run("fixed_likelihood", x, ma=-.35, d=1, transformation="log")
reg <- run("regression_likelihood", x, ma=-.35, include_mean=TRUE, transformation="log")
parameters <- run("arma_parameter_map", ma=NA_real_, initial=list(ma=0.2))
decoded <- run("arma_decode", parameters)
identification <- run("arma_identification", parameters, 12)
obj <- run("arma_objective_setup", x, ma=NA_real_, include_drift=TRUE, d=1, transformation="log",
           forecast_horizon=4L, backcast_horizon=2L)
center <- run("arma_objective", obj)
opt <- run("arma_optimize", obj)
z <- opt$coordinates
info <- run("arma_information", obj, z)
ri <- run("regression_information", obj, z)
res <- run("arma_residuals", obj, z)
interp <- run("interpolation_information", obj, z)
pred <- run("arma_forecasts", obj, z)
mom <- run("prediction_moments", c(.2,.4), matrix(c(.1,.02,.02,.3), 2), "log")
filter <- run("x11_filter_spec", "trend", 12)
musgrave <- run("x11_musgrave_spec", 12, 13, 3, 3.5)
seasonal <- run("x11_seasonal_spec", "s3x3", 12, 1)
filtered <- run("x11_filter", x, "trend", endpoints="mean")
process <- run("x11_seasonal_process", a, "s3x3")
policy <- run("x11_trend_policy", 12, ic_ratio=2.7)
trend <- run("x11_trend_select", a)
plan <- run("x11_seasonal_plan", 12, "msr", "d_final")
table <- run("x11_msr_table", a, a/10)
mp <- run("x11_msr_policy", 3.8)
pilot <- run("x11_msr_pilot", a)
selection <- run("x11_msr_select", a)
resolved <- run("x11_msr_resolve", plan, selection)
norm <- run("x11_seasonal_normalize", a, "s3x3", extend=2L)
initial <- run("x11_initial_additive", a, "s3x3")
cv <- run("tramo_critical_value", length(a))
season <- run("tramo_seasonality", a)
transform <- run("tramo_transform_decision", a, -.95, 1e-7)
model <- run("tramo_prepare_model", x, "TR3")
diff <- run("tramo_differencing_decision", a)
adjusted <- run("monthly_adjusted_seasonality", a, 1L)
td <- run("native_residual_trading_days_tests", a, a/10, 1949, 1)
wk <- run("seats_extract_wk", a, 2, d=1, bd=1, theta=-.5, btheta=-.4)
bridge <- run("seats_from_tramo", a, 240, 131, 2, d=1, bd=1, theta=-.5, btheta=-.4)
ts <- run("native_tramoseats_fit", a, "RSA5", forecast=4)
pre <- run("native_tramo_preprocess", a, "TRfull")
fit <- run("native_x13_fit", a, seasonal=rep("s3x3",12), trend_length=13)
est <- run("native_x13_estimated_fit", a, "RSA2c")
peaks <- run("seasonal_spectral_peaks", est$residuals$tsres)
fitted <- run("fitted_arma_information", est)
modules <- list(transform=list(aicc=-2), automodel=list(max_d=2L,max_bd=1L,ub1=1/1.0309278350515465,
    ub2=1/1.1363636363636365,cancel=.1,precision=1e-7,models_count=5L,max_p=2L,max_q=2L,
    max_bp=1L,max_bq=1L,balanced=FALSE,mixed=TRUE,accept_white_noise=FALSE,eps=1e-7),
    outliers=list(used=FALSE,max_round=30L,max_outliers=30L,tcrate=.7),
    ami=list(precision=1e-7,mean_precision=1e-5,va=0,reduce_va=.14286,ljung_box_limit=.95,
    check_mu=TRUE,accept_airline=FALSE,ur_limit=.95), regression=list(mean_test_initial=1.96,
    mean_test_final=1,tsig=1))
auto <- do.call(run,c(list(name="native_x13_fit_automatic",series=a,forecast=4L),modules))
# These newer entry points are validated separately from this paired manifest.
other_exports <- c("fit_batch", "native_x13_refresh", "native_x13_structure")
stopifnot(setequal(names(ref), setdiff(getNamespaceExports("rkalos"), other_exports)))
variants <- list(
    pseudo_level=native_x13_fit(a, seasonal=rep("s3x3",12), trend_length=13,
        mode="pseudo_additive", log=FALSE),
    forecasts_delta=arma_forecasts(obj,z,method="delta_profile_ml"),
    interpolation_delta=interpolation_information(obj,z,method="delta_profile_ml"),
    no_gaps=interpolation_information(arma_objective_setup(a,ma=-.35)),
    no_forecasts=arma_forecasts(obj,z,forecast_horizon=0,backcast_horizon=0),
    legacy=arma_residuals(obj,z,reporting="legacy"),
    joint=regression_information(obj,z,method="joint_profile_ml"),
    residual_df=arma_residuals(obj,z,scale="residual_df"),
    info_df=arma_information(obj,z,method="conditional_residual_df"),
    henderson=x11_filter(a,"henderson",length=13,endpoints="musgrave",ic_ratio=3.5),
    seasonal_endpoint=x11_filter(a,"s3x3",endpoints="seasonal"),
    trend_relative=x11_trend_select(a,mode="pseudo_additive",backcasts=2,forecasts=4))
time <- seq_along(a)
regressors <- list(mod_seven=ts(time %% 7,start=start(a),frequency=12),
                   mod_five=ts(time %% 5,start=start(a),frequency=12))
variants$regressors <- regression_likelihood(x,regressors=regressors,ma=-.35,variance=2,
    transformation="log",estimation_start=c(1950,2),estimation_end=c(1959,9))
variants$automatic_td <- do.call(native_x13_fit_automatic, c(list(series=a,forecast=4L,
    trading_days=TRUE,td_clustering=8L,easter=TRUE), modules))
variants$peaks_quarterly <- seasonal_spectral_peaks(native_x13_estimated_fit(UKgas, "RSA0")$residuals$tsres)
variants$arma_tramo <- fitted_arma_information(pre)
variants$arma_seats <- fitted_arma_information(ts)
variants$arma_automatic <- fitted_arma_information(auto)
variants$seats_kalman <- seats_extract_wk(a, 2, d=1, bd=1, theta=-.5, btheta=-.4,
                                         method="kalman_smoother")
variants$seats_variance <- seats_extract_wk(a, 0, d=1, bd=1, theta=-.5, btheta=-.4)
gaps <- replace(a, c(13, 16, 19, 20, 30), NA_real_)
variants$gaps_stock <- native_x13_estimated_fit(gaps, "RSA0")
variants$gaps_auto <- do.call(native_x13_fit_automatic, c(list(series=gaps,forecast=4L), modules))
variants$seats_gaps <- native_tramoseats_fit(gaps, "RSA0", forecast=4)
variants$gaps_tramo <- native_tramo_preprocess(gaps, "TR1")
span <- modules
span$outliers <- c(list(span=c(11L, 81L), types="AO"), span$outliers)
span$outliers$used <- TRUE
variants$limited_span <- do.call(native_x13_fit_automatic,
    c(list(series=replace(a,81,a[81]+300),forecast=4L), span))
q <- window(aggregate(a,nfrequency=4),start=c(1950,2))
quarterly_tramo <- list(complete=q, minimum=window(q, end=c(1955,3)),
                        gaps=replace(q,c(7L,12L),NA_real_), outlier=replace(q,16L,3*q[16L]))
for (case in names(quarterly_tramo)) {
    for (preset in c("TR1", "TR3", "TRfull")) {
        key <- paste("tramo", case, preset, sep="_")
        variants[[key]] <- native_tramo_preprocess(quarterly_tramo[[case]], preset)
    }
}
quarterly_gaps <- replace(q, c(1L, 7L, length(q)), NA_real_)
variants$prepare_quarterly <- tramo_prepare_model(quarterly_gaps, "TR1")
variants$filter_quarterly <- x11_filter(quarterly_gaps, "trend")
variants$seats_variance_quarterly <- seats_extract_wk(q, 0, d=1, bd=1, theta=-.5, btheta=-.4,
                                                      log=TRUE, method="kalman_smoother")
variants$td_quarterly <- native_residual_trading_days_tests(q, q/10, 1950, 4, frequency=4)
variants$fixed_quarterly <- native_x13_fit(q, seasonal=rep("s3x3",4), trend_length=5)
variants$automatic_quarterly <- do.call(native_x13_fit_automatic,
    c(list(series=q,backcast=3L,forecast=2L), modules))
for (preset in c("RSA0","RSA1","RSA2","RSA3","RSA4","RSA5","RSAfull"))
    variants[[paste0("seats_",preset)]] <- native_tramoseats_fit(q,preset,forecast=4)
for (preset in c("RSA0","RSA1","RSA2c"))
    variants[[paste0("x13_",preset)]] <- native_x13_estimated_fit(q,preset)
variants$arma_tr0 <- fitted_arma_information(variants$seats_RSA0)
variants$arma_quarterly <- fitted_arma_information(variants$x13_RSA0)
# Strip S3 classes and serialize data frames by column, retaining missing entries.
plain <- function(v) {
    if (inherits(v, "native_tramo_preprocess")) {
        first <- start(v$residuals$tsres)
        v$residuals$start_year <- first[1]
        v$residuals$start_month <- first[2]
    }
    # Preserve the forecast start period before removing time series attributes.
    if (is.list(v) && identical(v$method, "tramoseats") && is.ts(v$series_forecast_stdev)) {
        first <- start(v$series_forecast_stdev)
        v$series_forecast_domain <- list(start_year=first[1], start_month=first[2],
                                         length=length(v$series_forecast_stdev))
    }
    if (is.list(v)) return(lapply(v, plain))
    if (is.matrix(v)) return(unname(v))
    if (is.factor(v)) return(as.character(v))
    if (is.atomic(v)) return(as.vector(v))
    v
}
# Keep all binary64 values round-trippable for exact comparisons.
write_json(plain(list(series=a, gas=UKgas, modules=modules, reference=ref, variants=variants)), commandArgs(TRUE)[1],
           digits=17, null="null", na="string", auto_unbox=TRUE)
