#pragma once

#include "x11_options.hpp"
#include <kalos/x13_automatic.hpp>
#include <array>
#include <optional>
#include <utility>

namespace pykalos_options {
namespace py = pybind11;

inline kalos::OutlierType x13_outlier(const std::string& code) {
    using O = kalos::OutlierType;
    if (code == "AO") return O::Additive;
    if (code == "LS") return O::LevelShift;
    if (code == "TC") return O::TransitoryChange;
    if (code == "SO") return O::SeasonalOutlier;
    throw py::value_error("unknown X-13 outlier type: " + code);
}

// The Python slice [first, stop) becomes a zero-based inclusive core span.
inline std::pair<int, int> x13_span(py::handle value, std::size_t n) {
    const auto [first, stop] = value.cast<std::pair<int, int>>();
    if (first < 0 || first >= stop || static_cast<std::size_t>(stop) > n)
        throw py::value_error("X-13 span is outside the observed series");
    return {first, stop - 1};
}

inline void add_x13_regressor(kalos::X13AutomaticRequest& req, const py::dict& column) {
    using namespace kalos;
    const int cls = column["class"].cast<int>(), effect = column["effect"].cast<int>();
    if (cls < 0 || cls > static_cast<int>(X13VariableClass::user) ||
        effect < 0 || effect > static_cast<int>(X13Component::calendar_effect))
        throw py::value_error("invalid X-13 regressor class or effect");
    X13Regressor term;
    term.values = column["values"].cast<std::vector<double>>();
    term.cls = static_cast<X13VariableClass>(cls);
    term.effect = static_cast<X13Component>(effect);
    if (column.contains("fixed")) term.fixed = column["fixed"].cast<std::optional<double>>();
    // Free weekday contrasts are selected together by the calendar module.
    if (term.cls == X13VariableClass::days_related && !term.fixed)
        req.trading_day_columns.push_back(std::move(term.values));
    else
        req.regressors.push_back(std::move(term));
}

// Both controlled routes receive the same normalized dictionary. Consume
// every Python value here, before enqueuing a fit or releasing the GIL.
inline X11Overrides apply_x13_controls(kalos::X13AutomaticRequest& req, const py::dict& control) {
    using namespace kalos;
    auto x11 = apply_x11_options(req.x11, control);
    if (!req.x11.sigma_groups.empty() && static_cast<int>(req.x11.sigma_groups.size()) != req.frequency)
        throw py::value_error("sigma_groups must have one group per calendar period");
    for (const auto& item : control) {
        const auto key = item.first.cast<std::string>();
        const auto value = item.second;
        if (x11.count(key)) continue;
        if (key == "orders") req.fixed_orders = value.cast<std::array<int, 6>>();
        else if (key == "fixed_coefficients") req.fixed_coefficients = value.cast<std::vector<std::optional<double>>>();
        else if (key == "regressors") {
            for (auto column : value) add_x13_regressor(req, column.cast<py::dict>());
        } else if (key == "fixed_td") req.fixed_td = value.cast<std::vector<std::optional<double>>>();
        else if (key == "fixed_lp") req.fixed_lp = value.cast<double>();
        else if (key == "fixed_easter") req.fixed_easter = value.cast<double>();
        else if (key == "transform") {
            const auto code = value.cast<std::string>();
            if (code == "auto") req.fixed_log.reset();
            else if (code == "log" || code == "none") req.fixed_log = code == "log";
            else throw py::value_error("unknown transformation: " + code);
        } else if (key == "fixed_drift") req.fixed_drift = value.cast<bool>();
        else if (key == "mean") {
            req.initial_mean = value.cast<bool>();
            req.check_mu = false;
            req.mean_test_initial = req.mean_test_final = 0.;
        } else if (key == "estimation") req.estimation_span = x13_span(value, req.input.size());
        else if (key == "preprocessing") req.preprocessing = value.cast<bool>();
        else if (key == "allow_endpoint_gaps") req.allow_endpoint_gaps = value.cast<bool>();
        else if (key == "detection") {
            if (py::len(value)) req.outlier_span = x13_span(value, req.input.size());
            else req.outlier_span.reset();
        } else if (key == "outliers" || key == "fixed_outliers") {
            auto& terms = key == "outliers" ? req.specified_outliers : req.fixed_outliers;
            for (auto row : value) {
                const auto term = row.cast<py::dict>();
                const auto pos = term["position"].cast<std::size_t>();
                if (pos >= req.input.size()) throw py::value_error("outlier position outside series");
                terms.emplace_back(x13_outlier(term["type"].cast<std::string>()), pos);
            }
        } else if (key == "outlier_types") {
            req.outlier_types.clear();
            for (auto code : value) req.outlier_types.push_back(x13_outlier(code.cast<std::string>()));
            req.outliers_used = !req.outlier_types.empty();
        } else if (key == "tcrate") req.tcrate = value.cast<double>();
        else if (key == "critical_value") req.va = value.cast<double>();
        else if (key == "aicc") req.aicc_log_correction = value.cast<double>();
        else if (key == "precision") req.precision = value.cast<double>();
        else if (key == "max_round") req.outlier_max_round = value.cast<std::size_t>();
        else if (key == "easter") req.use_easter_detection = value.cast<bool>();
        else if (key == "trading_days") req.automatic_trading_days = value.cast<bool>();
        else if (key == "retain_trading_days") req.retain_trading_days = value.cast<bool>();
        else if (key == "julian_easter") req.julian_easter = value.cast<bool>();
        else if (key == "td_length_of_period") req.td_length_of_period = value.cast<bool>();
        else if (key == "period_adjustment") req.period_adjustment = value.cast<int>();
        else if (key == "calendar_test") {
            using Test = X13AutomaticRequest::CalendarTest;
            const auto code = value.cast<std::string>();
            if (code == "Aic") req.calendar_test = Test::aicc;
            else if (code == "Bic") req.calendar_test = Test::bic;
            else if (code == "WaldTest") req.calendar_test = Test::wald;
            else throw py::value_error("unknown calendar test: " + code);
        } else if (key == "stock_day") req.stock_day = value.cast<int>();
        else if (key == "td_clustering") req.td_clustering = value.cast<int>();
        else if (key == "td_leap_year") req.td_leap_year = value.cast<bool>();
        else if (key == "td_auto_adjust") req.td_auto_adjust = value.cast<bool>();
        else if (key == "easter_duration") req.initial_easter_duration = value.cast<int>();
        else if (key == "easter_test_duration") req.easter_durations = {value.cast<int>()};
        else if (key == "seasonal") {
            req.seasonal.clear();
            for (auto name : value) req.seasonal.push_back(seasonal_from_name(name.cast<std::string>()));
        } else if (key == "robust_transform") req.robust_transform = value.cast<bool>();
        else if (key == "mode") {
            const auto mode = value.cast<std::string>();
            req.mode = mode_from_name(mode);
            req.x11.undefined_mode = mode == "undefined";
        } else if (key == "trend_length") req.trend_length = value.cast<int>();
        else if (key == "lower_sigma") req.lower_sigma = value.cast<double>();
        else if (key == "upper_sigma") req.upper_sigma = value.cast<double>();
        else if (key == "forecast") req.forecast = value.cast<int>();
        else if (key == "backcast") req.backcast = value.cast<int>();
        else throw py::value_error("unknown X-13 control: " + key);
    }
    if (req.retain_trading_days) req.automatic_trading_days = false;
    if (control.contains("detection") && !req.outlier_span) req.outliers_used = false;
    // The core only materializes fixed calendar columns on these branches.
    // Otherwise an explicitly requested coefficient would be silently lost.
    if (!req.preprocessing && (!req.fixed_td.empty() || req.fixed_lp || req.fixed_easter ||
        !req.regressors.empty() || !req.trading_day_columns.empty() || !req.specified_outliers.empty() ||
        !req.fixed_coefficients.empty()))
        throw py::value_error("X-13 regressors and fixed coefficients require preprocessing");
    if (!req.fixed_td.empty() && (!req.retain_trading_days || !req.trading_day_columns.empty()))
        throw py::value_error("fixed_td requires retained built-in trading days");
    if (req.fixed_lp && !(req.retain_trading_days && req.td_leap_year))
        throw py::value_error("fixed_lp requires retain_trading_days and td_leap_year");
    if (req.fixed_easter && (req.use_easter_detection || req.initial_easter_duration <= 0))
        throw py::value_error("fixed_easter requires easter_duration and no Easter detection");
    if (!req.preprocessing && !control.contains("mode") && req.mode == X11DecompositionMode::additive)
        req.x11.undefined_mode = true;
    return x11;
}
}  // namespace pykalos_options
