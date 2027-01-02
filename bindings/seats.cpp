#include "batch.hpp"
#include "combined_seasonality.hpp"
#include "records.hpp"
#include "tramo_options.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <kalos/tramo_seats_pipeline.hpp>
#include <kalos/arma_diagnostics.hpp>
#include <kalos/calendar_generation.hpp>
#include <kalos/numerics.hpp>
#include <cmath>
#include <optional>
#include <limits>

namespace py = pybind11;
using namespace pybind11::literals;

namespace {
py::list components(const std::vector<kalos::seats_component_series>& rows) {
    static constexpr const char* types[] = {"Series", "Trend", "Seasonal", "SeasonallyAdjusted", "Irregular", "CalendarEffect"};
    static constexpr const char* information[] = {"Value", "Stdev", "Forecast", "StdevForecast", "Backcast", "StdevBackcast"};
    py::list result;
    for (const auto& row : rows) {
        result.append(py::dict("component"_a=types[static_cast<int>(row.component)],
            "information"_a=information[static_cast<int>(row.information)],
            "start_year"_a=row.start_year, "start_month"_a=row.start_month, "values"_a=row.values));
    }
    return result;
}

py::dict wk_test(const kalos::seats_wk_test& test) {
    auto number = [](double value) -> py::object {
        return std::isfinite(value) ? py::cast(value) : py::none();
    };
    return py::dict("status"_a=test.status, "n"_a=test.n,
                    "estimate"_a=number(test.estimate), "theory"_a=number(test.theory),
                    "standard_error"_a=number(test.standard_error), "p_value"_a=number(test.p_value));
}

py::object effective_model(const std::optional<kalos::seats_effective_model>& model) {
    if (!model) return py::none();
    const auto& m = *model;
    const auto [p, d, q, bp, bd, bq] = m.orders();
    return py::dict("period"_a=m.period, "p"_a=p, "d"_a=d, "q"_a=q, "bp"_a=bp, "bd"_a=bd, "bq"_a=bq,
                    "phi"_a=m.phi, "bphi"_a=m.bphi, "theta"_a=m.theta, "btheta"_a=m.btheta,
                    "mean_correction"_a=m.mean_correction, "log"_a=m.log,
                    "innovation_variance"_a=m.innovation_variance, "noise_variance"_a=m.noise_variance);
}

py::dict extraction(const kalos::seats_extract_wk_result& wk, py::dict diagnostics = py::dict()) {
    const auto status = wk.fact("status");
    py::dict result("status"_a=status, "initial"_a=components(wk.initial_components()),
                    "final"_a=components(wk.final_components()),
                    "effective_model"_a=effective_model(wk.effective_model),
                    "parameters_cut_off"_a=wk.parameters_cut_off,
                    "model_approximated"_a=wk.model_approximated,
                    "noisy_model_used"_a=wk.noisy_model_used,
                    "model_changed"_a=wk.model_changed);
    if (status == "ok") {
        const auto& tests = wk.wk_diagnostics;
        diagnostics["seats_wk"] = py::dict(
            "seasonal_variance"_a=wk_test(tests.seasonal_variance),
            "irregular_variance"_a=wk_test(tests.irregular_variance),
            "cross_correlation"_a=wk_test(tests.cross_correlation));
    }
    if (!diagnostics.empty()) result["diagnostics"] = std::move(diagnostics);
    return result;
}

py::dict decomposition(const kalos::tramo_seats_pipeline_result& output, py::dict diagnostics = py::dict()) {
    auto result = extraction(output.extraction, std::move(diagnostics));
    result["merged"] = components(output.finals);
    result["effective_backcast"] = output.effective_backcast;
    result["effective_forecast"] = output.effective_forecast;
    return result;
}

py::dict residuals(int year, int month, const std::vector<double>& values, double standard_error,
                   int arma_parameters, int frequency = 12) {
    kalos::LjungBoxTest lb;
    std::optional<kalos::ResidualNormalityTest> normality;
    {
        py::gil_scoped_release release;
        lb = kalos::tramo_residual_ljung_box(values, arma_parameters, frequency == 4 ? 16 : 24);
        normality = kalos::tramo_residual_normality(values);
    }
    py::object dh = py::none();
    if (normality) dh = py::dict("value"_a=normality->value, "pvalue"_a=normality->p, "df"_a=normality->df);
    return py::dict("start_year"_a=year, "start_month"_a=month, "tsres"_a=values,
                    "ser"_a=standard_error, "doornikhansen"_a=dh,
                    "lb"_a=py::dict("value"_a=lb.value, "pvalue"_a=lb.p, "df"_a=lb.df, "lags"_a=(frequency == 4 ? 16 : 24)));
}

void attach_calendar(const kalos::TramoFittedCalendar& fitted, py::dict& model, py::list& variables) {
    const auto& selected = fitted.selection;
    const auto td = selected.trading_days;
    using TD = kalos::TramoTradingDays;
    std::vector<std::string> names;
    const char* trading_days = "none";
    switch (td) {
        case TD::None: break;
        case TD::WorkingDays: trading_days = "working_days"; break;
        case TD::TradingDays: trading_days = "trading_days"; break;
        case TD::TD2c: trading_days = "td2c"; break;
        case TD::TD3: trading_days = "td3"; break;
        case TD::TD3c: trading_days = "td3c"; break;
        case TD::TD4: trading_days = "td4"; break;
    }
    const auto dimension = kalos::tramo_trading_days_dimension(td);
    for (int i = 0; i < dimension; ++i)
        names.push_back(dimension == 1 ? "td" : "td[" + std::to_string(i) + "]");
    if (selected.leap_year) names.emplace_back("lp");
    if (selected.easter) names.emplace_back("easter");
    const auto count = selected.regressor_count();
    if (count + names.size() != fitted.coefficients.size() ||
        (!fitted.fixed.empty() && fitted.fixed.size() != fitted.coefficients.size()))
        throw std::logic_error("incomplete fitted TRAMO calendar");
    if (count)
        model["regressor_coefficients"] = std::vector<double>(fitted.coefficients.begin(),
                                                              fitted.coefficients.begin() + count);
    py::dict coefficients;
    for (std::size_t i = 0; i < names.size(); ++i) {
        coefficients[py::str(names[i])] = fitted.coefficients[count + i];
        variables.append(py::dict("name"_a=names[i], "coefficient"_a=fitted.coefficients[count + i]));
    }
    py::dict details("trading_days"_a=trading_days, "leap_year"_a=selected.leap_year,
                     "easter"_a=selected.easter, "coefficients"_a=coefficients);
    if (!fitted.fixed.empty())
        details["fixed"] = std::vector<bool>(fitted.fixed.begin() + count, fitted.fixed.end());
    model["calendar"] = std::move(details);
}

template<class Fit>
py::dict arma_information(const Fit& fit) {
    return py::dict("score"_a=fit.arma_score, "covariance"_a=fit.arma_covariance);
}

py::dict preprocessing(const kalos::TramoFitResult& fit, bool include_calendar,
                       std::optional<std::size_t> manual_count = std::nullopt) {
    py::dict result("status"_a=fit.status);
    if (fit.status != "available") {
        result["refusal_note"] = fit.refusal_note;
        return result;
    }
    const auto& o = fit.orders;
    py::dict model("orders"_a=py::dict("p"_a=o.p, "d"_a=o.d, "q"_a=o.q, "bp"_a=o.bp, "bd"_a=o.bd, "bq"_a=o.bq),
                   "parameters"_a=fit.parameters, "log"_a=fit.log, "mean_correction"_a=fit.mean,
                   "mean_coefficient"_a=fit.mean ? py::cast(fit.regression_coefficients.at(0)) : py::none());
    // Fit parameters are in JVM order, with regular and seasonal AR preceding MA.
    const std::pair<const char*, int> sizes[] = {{"phi", o.p}, {"bphi", o.bp}, {"theta", o.q}, {"btheta", o.bq}};
    std::size_t offset = 0;
    for (const auto& [name, count] : sizes) {
        const auto length = static_cast<std::size_t>(count);
        if (length > fit.parameters.size() - offset) throw std::logic_error("incomplete fitted TRAMO model");
        model[name] = std::vector<double>(fit.parameters.begin() + offset, fit.parameters.begin() + offset + length);
        offset += length;
    }
    if (offset != fit.parameters.size()) throw std::logic_error("unexpected fitted TRAMO parameters");
    py::list variables;
    static constexpr const char* types[] = {"AO", "LS", "TC", "SO"};
    if (fit.mean) variables.append(py::dict("name"_a="const", "coefficient"_a=fit.regression_coefficients.at(0)));
    if (include_calendar) attach_calendar(fit.calendar, model, variables);
    py::list outliers;
    for (const auto& variable : fit.variables) {
        py::dict term("name"_a=variable.name, "type"_a=types[static_cast<int>(variable.type)],
                      "position"_a=variable.position, "coefficient"_a=variable.coefficient);
        if (manual_count) term["autoout"] = outliers.size() >= *manual_count;
        outliers.append(term);
        variables.append(term);
    }
    model["outliers"] = std::move(outliers);
    result["model"] = std::move(model);
    result["variables"] = std::move(variables);
    result["regression_covariance"] = pykalos_records::square_rows(fit.covariance.covariance, fit.covariance.n);
    result["likelihood"] = py::dict("log_likelihood"_a=fit.ls_ll, "transformation_adjustment"_a=fit.ls_tadj,
                                    "adjusted_log_likelihood"_a=fit.ls_all, "ssq"_a=fit.ls_ssq,
                                    "effective"_a=fit.ls_eff, "estimated"_a=fit.ls_npar,
                                    "arma"_a=arma_information(fit));
    const auto& b = fit.builder;
    const auto start = kalos::TimeDomain(b.estimation_year, b.estimation_position + 1, b.annual_frequency, b.estimation_length)
                           .at(b.estimation_length - static_cast<int>(fit.full_residuals.size()));
    const double ser = kalos::tramo_residual_standard_error(fit.ls_ssq, fit.ls_eff, fit.ls_npar);
    const int free_arma = o.p + o.q + o.bp + o.bq - static_cast<int>(fit.fixed_arma_parameters);
    result["residuals"] = residuals(start.first, start.second, fit.full_residuals, ser, free_arma, b.annual_frequency);
    return result;
}

using TramoProduct = std::pair<kalos::tramo_seats_automatic_result, kalos::tramo_tr0_forecast_errors_result>;

py::dict collect_fit(const TramoProduct& fitted, int frequency, bool include_calendar,
                     std::optional<std::size_t> manual_count = std::nullopt) {
    const auto& output = fitted.first;
    const auto& errors = fitted.second;
    auto result = preprocessing(output.preprocessing, include_calendar, manual_count);
    result["series_forecast_stdev_status"] = errors.status;
    result["series_forecast_stdev"] = errors.standard_errors;
    result["preprocessing_status"] = result["status"];
    auto diagnostics = pykalos_diagnostics::seasonality(kalos::seats_si_seasonality(
        output.decomposition.extraction.final_components(), frequency, output.preprocessing.log));
    result.attr("update")(decomposition(output.decomposition, std::move(diagnostics)));
    if (include_calendar) {
        result["calendar_effect_forecast"] = py::list();
        for (const auto& row : output.decomposition.finals) {
            if (row.component != kalos::seats_component::series ||
                (row.information != kalos::seats_information::value &&
                 row.information != kalos::seats_information::forecast)) continue;
            if (row.start_year < std::numeric_limits<int>::min() || row.start_year > std::numeric_limits<int>::max())
                throw std::out_of_range("TRAMO calendar year exceeds the native range");
            const kalos::calendar_domain domain{static_cast<int>(row.start_year), row.start_month, frequency,
                                               static_cast<int>(row.values.size())};
            const auto& model = output.preprocessing;
            auto effects = kalos::tramo_stock_calendar_effect_original_scale(model.calendar, domain, model.log);
            const char* key = row.information == kalos::seats_information::value ?
                "calendar_effect" : "calendar_effect_forecast";
            result[key] = std::move(effects);
        }
    }
    return result;
}

kalos::tramo_seats_model_request model(std::vector<double> series, const py::dict& spec) {
    kalos::tramo_seats_model_request request;
    request.series = std::move(series);
    request.frequency = request.period = spec["frequency"].cast<int>();
    if (request.frequency != 4 && request.frequency != 12) throw py::value_error("expected quarterly or monthly data");
    request.start_year = spec["start_year"].cast<int>();
    request.start_month = (spec["start_month"].cast<int>() - 1) * (12 / request.frequency) + 1;
    request.d = spec["d"].cast<int>();
    request.bd = spec["bd"].cast<int>();
    request.log = spec["log"].cast<bool>();
    request.mean_correction = spec["mean_correction"].cast<bool>();
    request.phi = spec["phi"].cast<std::vector<double>>();
    request.bphi = spec["bphi"].cast<std::vector<double>>();
    request.theta = spec["theta"].cast<std::vector<double>>();
    request.btheta = spec["btheta"].cast<std::vector<double>>();
    request.forecast_count = spec["forecast"].cast<int>();
    request.backcast_count = spec["backcast"].cast<int>();
    return request;
}
}

void bind_seats(py::module_& module) {
    auto bind_preprocessor = [&](const char* name, auto estimate, bool include_calendar = false) {
        module.def(name, [estimate, include_calendar](const std::vector<double>& series, int year, int period, int frequency) {
            kalos::TramoFitResult fit;
            {
                py::gil_scoped_release release;
                fit = estimate(series, year, period, frequency);
            }
            return preprocessing(fit, include_calendar);
        }, py::arg("series"), py::arg("year"), py::arg("period"), py::arg("frequency") = 12);
    };
    bind_preprocessor("_estimate_tramo_tr1", kalos::estimate_tramo_tr1_at_frequency);
    bind_preprocessor("_estimate_tramo_tr3", kalos::estimate_tramo_tr3_at_frequency);
    bind_preprocessor("_estimate_tramo_trfull", kalos::estimate_tramo_trfull_at_frequency, true);
    module.def("_seats_extract_wk", [](std::vector<double> series, const py::dict& spec) {
        auto request = model(std::move(series), spec);
        request.innovation_variance = spec["innovation_variance"].cast<double>();
        request.xl = spec["xl"].cast<double>();
        request.epsphi = spec["epsphi"].cast<double>();
        request.rmod = spec["rmod"].cast<double>();
        request.smod = spec["smod"].cast<double>();
        request.smod_pi = spec["smod_pi"].cast<double>();
        const auto approximation = spec["approximation"].cast<std::string>();
        request.mode = approximation == "none" ? kalos::seats_approx_mode::none :
            approximation == "legacy" ? kalos::seats_approx_mode::legacy : kalos::seats_approx_mode::noisy;
        request.components_method = spec["method"].cast<std::string>() == "burman" ?
            kalos::seats_components_method::burman : kalos::seats_components_method::kalman_smoother;
        request.bias = spec["bias"].cast<std::string>() == "legacy" ?
            kalos::seats_bias_correction::legacy : kalos::seats_bias_correction::none;
        kalos::seats_extract_wk_result result;
        {
            py::gil_scoped_release release;
            result = kalos::seats_extract_wk(request);
        }
        return extraction(result);
    });
    module.def("_seats_from_tramo", [](std::vector<double> series, const py::dict& spec) {
        auto request = model(std::move(series), spec);
        kalos::TramoFitResult fit;
        fit.status = "available";
        auto& builder = fit.builder;
        builder.annual_frequency = request.frequency;
        builder.domain_year = builder.estimation_year = request.start_year;
        builder.domain_position = builder.estimation_position = spec["start_month"].cast<int>() - 1;
        builder.domain_length = builder.estimation_length = static_cast<int>(request.series.size());
        builder.interpolated = std::move(request.series);
        fit.orders.d = request.d;
        fit.orders.bd = request.bd;
        auto append = [&](int& order, const std::vector<double>& values) {
            order = static_cast<int>(values.size());
            fit.parameters.insert(fit.parameters.end(), values.begin(), values.end());
        };
        append(fit.orders.p, request.phi);
        append(fit.orders.bp, request.bphi);
        append(fit.orders.q, request.theta);
        append(fit.orders.bq, request.btheta);
        fit.log = request.log;
        fit.mean = request.mean_correction;
        fit.ls_ssq = spec["ssq"].cast<double>();
        fit.ls_eff = spec["effective"].cast<int>();
        fit.ls_npar = spec["estimated"].cast<int>();
        for (const auto& item : spec["outliers"].cast<py::list>()) {
            const auto row = item.cast<py::dict>();
            kalos::TramoFitVariable variable;
            variable.type = static_cast<kalos::TramoOutlierKind>(row["type"].cast<int>());
            variable.position = row["position"].cast<int>();
            variable.coefficient = row["coefficient"].cast<double>();
            fit.variables.push_back(variable);
        }
        kalos::tramo_seats_pipeline_result result;
        {
            py::gil_scoped_release release;
            result = kalos::run_tramo_seats_pipeline(fit, request.backcast_count, request.forecast_count);
        }
        return decomposition(result);
    });
    module.def("_tramoseats_controlled", [](std::vector<double> series, int year, int month,
            int backcast, int forecast, int frequency, const std::string& preset, const py::dict& control, bool defer) {
        const auto name = "TR" + preset.substr(3);
        auto opts = pykalos_tramo::controls(control, name, series, year, month, frequency, backcast, forecast);
        const bool include_calendar = opts.fit.calendar || name == "TR2" || name == "TR4" || name == "TR5" || name == "TRfull";
        const auto manual_count = opts.fit.outliers.size();
        return pykalos_batch::submit(defer, [=, series = std::move(series), opts = std::move(opts)] {
            kalos::tramo_seats_automatic_result output;
            output.preprocessing = kalos::estimate_tramo_controlled(series, year, month, name, frequency, opts.fit);
            output.decomposition = kalos::run_tramo_seats_pipeline(output.preprocessing, backcast, forecast, opts.seats);
            auto errors = kalos::tramo_selected_forecast_errors(output.preprocessing, forecast);
            return TramoProduct{std::move(output), std::move(errors)};
        }, [=](const TramoProduct& fitted) {
            return collect_fit(fitted, frequency, include_calendar, manual_count);
        });
    }, py::arg("series"), py::arg("year"), py::arg("month"), py::arg("backcast"), py::arg("forecast"),
       py::arg("frequency"), py::arg("preset"), py::arg("control"), py::arg("defer") = false);
    module.def("_tramoseats_automatic", [](const std::vector<double>& series, int year, int month,
            int backcast, int forecast, int frequency, const std::string& preset, bool defer) {
        const bool include_calendar = preset != "RSA1" && preset != "RSA3";
        return pykalos_batch::submit(defer, [=] {
            kalos::tramo_seats_automatic_result output;
            kalos::tramo_tr0_forecast_errors_result errors;
            if (preset == "RSA3") {
                output = kalos::run_tramo_seats_rsa3_at_frequency(series, year, month, backcast, forecast, frequency);
                errors = kalos::tramo_tr3_forecast_errors(output.preprocessing, forecast);

            } else if (preset == "RSA1") {
                output = kalos::run_tramo_seats_rsa1_at_frequency(series, year, month, backcast, forecast, frequency);
                errors = kalos::tramo_tr1_forecast_errors(output.preprocessing, forecast);
            } else {
                if (preset == "RSAfull") {
                    output = kalos::run_tramo_seats_rsafull_at_frequency(series, year, month, backcast, forecast, frequency);
                } else if (preset == "RSA2" || preset == "RSA4" || preset == "RSA5") {
                    output.preprocessing = kalos::estimate_tramo_tested_calendar(series, year, month, "TR" + preset.substr(3), frequency);
                    output.decomposition = kalos::run_tramo_seats_pipeline(output.preprocessing, backcast, forecast);
                } else {
                    throw std::invalid_argument("unknown TRAMO/SEATS template");
                }
                errors = kalos::tramo_selected_forecast_errors(output.preprocessing, forecast);
            }
            return std::make_pair(std::move(output), std::move(errors));
        }, [=](const TramoProduct& fitted) {
            return collect_fit(fitted, frequency, include_calendar);
        });
    }, py::arg("series"), py::arg("year"), py::arg("month"), py::arg("backcast"), py::arg("forecast"), py::arg("frequency"), py::arg("preset"), py::arg("defer") = false);
    module.def("_tramoseats_rsa0", [](const std::vector<double>& series, int year, int month,
                                      int backcast, int forecast, int frequency, bool defer) {
        return pykalos_batch::submit(defer, [=] {
            kalos::tramo_seats_rsa0_result output;
            kalos::tramo_tr0_forecast_errors_result errors;
            output = kalos::run_tramo_seats_rsa0_at_frequency(series, year, month, backcast, forecast, frequency);
            errors = kalos::tramo_tr0_forecast_errors(output.preprocessing, forecast);
            return std::make_pair(std::move(output), std::move(errors));
        }, [=](const auto& fitted) {
            const auto& output = fitted.first;
            const auto& errors = fitted.second;
            auto diagnostics = pykalos_diagnostics::seasonality(kalos::seats_si_seasonality(
                output.decomposition.extraction.final_components(), frequency, output.preprocessing.model.log));
            auto result = decomposition(output.decomposition, std::move(diagnostics));
            result["series_forecast_stdev_status"] = errors.status;
            result["series_forecast_stdev"] = errors.standard_errors;
            const auto& fit = output.preprocessing;
            const auto& model = fit.model;
            const auto& observed = fit.residuals;
            result["residuals"] = residuals(observed.start_year, observed.start_month, observed.values, observed.standard_error, 2, frequency);
            result["model"] = py::dict(
                "orders"_a=py::dict("p"_a=model.phi.size(), "d"_a=model.d, "q"_a=model.theta.size(),
                                    "bp"_a=model.bphi.size(), "bd"_a=model.bd, "bq"_a=model.btheta.size()),
                "d"_a=model.d, "bd"_a=model.bd,
                "phi"_a=model.phi, "bphi"_a=model.bphi, "theta"_a=model.theta, "btheta"_a=model.btheta,
                "log"_a=model.log, "mean_correction"_a=model.mean_correction,
                "mean_coefficient"_a=fit.mean_coefficient, "innovation_variance"_a=model.innovation_variance);
            result["regression_covariance"] = pykalos_records::square_rows({fit.mean_variance}, 1);
            result["likelihood"] = py::dict("log_likelihood"_a=fit.log_likelihood, "ssq"_a=fit.residual_ssq,
                "effective"_a=fit.effective_observations, "estimated"_a=fit.estimated_parameters,
                "arma"_a=arma_information(fit));
            return result;
        });
    }, py::arg("series"), py::arg("year"), py::arg("month"), py::arg("backcast"), py::arg("forecast"), py::arg("frequency"), py::arg("defer") = false);
}
