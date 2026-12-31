#pragma once

#include <kalos/tramo_seats_pipeline.hpp>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <memory>
#include <string>
#include <vector>

namespace pykalos_tramo {
namespace py = pybind11;

// Convert the validated request before submitting a fit. Batch workers may
// use only owned C++ data, including the regressors and fixed effects.
struct Controls {
    kalos::TramoFitControl fit;
    kalos::TramoSeatsControl seats;
};

template<class T>
void read(const py::dict& settings, const char* key, T& value) {
    if (settings.contains(key)) value = settings[key].cast<T>();
}

inline std::vector<double> fixed_coefficients(py::handle values) {
    std::vector<double> result;
    for (auto v : values)
        result.push_back(v.is_none() ? std::numeric_limits<double>::quiet_NaN() : v.cast<double>());
    return result;
}

inline kalos::TramoTradingDays trading_days(const std::string& code) {
    using TD = kalos::TramoTradingDays;
    if (code == "None") return TD::None;
    if (code == "WorkingDays") return TD::WorkingDays;
    if (code == "TradingDays") return TD::TradingDays;
    if (code == "TD2c") return TD::TD2c;
    if (code == "TD3") return TD::TD3;
    if (code == "TD3c") return TD::TD3c;
    if (code == "TD4") return TD::TD4;
    throw py::value_error("unknown TRAMO trading-day grouping");
}

inline void calendar(const py::dict& opts, kalos::TramoFitControl& fit) {
    auto& cal = *fit.calendar;
    auto& terms = cal.terms;
    using TD = kalos::TramoTradingDays;
    if (opts.contains("td")) terms.trading_days = trading_days(opts["td"].cast<std::string>());
    if (opts.contains("test")) {
        const auto test = opts["test"].cast<std::string>();
        terms.test_days = test != "None";
        cal.joint_test = test == "Joint_F";
    }
    read(opts, "automatic", cal.automatic);
    if (opts.contains("criterion")) {
        using Selection = kalos::TramoCalendarControl::Selection;
        const auto criterion = opts["criterion"].cast<std::string>();
        cal.selection = criterion == "Aic" ? Selection::Aicc :
                        criterion == "Bic" ? Selection::Bic : Selection::FTest;
        cal.automatic = true;
    }
    read(opts, "tested_td", terms.tested_td);
    if (terms.tested_td) {
        cal.automatic = false;
        terms.trading_days = TD::None;
    }
    read(opts, "auto_adjust", cal.auto_adjust);
    if (opts.contains("adjust")) {
        using LOP = kalos::tramo_lop;
        const auto adjust = opts["adjust"].cast<std::string>();
        terms.preadjustment = adjust == "LeapYear" ? LOP::leap_year :
                              adjust == "LengthOfPeriod" ? LOP::length_of_period : LOP::none;
    }
    read(opts, "ptest", cal.significance);
    if (cal.automatic) terms.test_days = true;
    if (opts.contains("lp")) {
        const auto lp = opts["lp"].cast<std::string>();
        terms.leap_year = lp != "None";
        terms.length_of_period = lp == "LengthOfPeriod";
    }
    if (terms.trading_days == TD::None && !cal.automatic) terms.leap_year = false;
    read(opts, "stock_day", terms.stock_day);
    if (terms.stock_day) {
        if (cal.automatic && !opts.contains("test")) terms.test_days = false;
        cal.automatic = false;
        terms.trading_days = TD::TradingDays;
        terms.leap_year = false;
    }
    if (opts.contains("easter")) {
        const auto easter = opts["easter"].cast<std::string>();
        terms.easter = easter != "Unused";
        terms.easter_end_position = easter == "IncludeEasterMonday" ? 1 : easter == "IncludeEaster" ? 0 : -1;
    }
    read(opts, "easter_test", terms.test_easter);
    read(opts, "duration", terms.easter_duration);
    read(opts, "julian", terms.julian);
    if (opts.contains("fixed_td")) {
        fit.fixed_td = fixed_coefficients(opts["fixed_td"]);
        if (std::all_of(fit.fixed_td.begin(), fit.fixed_td.end(), [](double x) { return std::isnan(x); }))
            fit.fixed_td.clear();
    }
    read(opts, "fixed_lp", fit.fixed_lp);
    read(opts, "fixed_easter", fit.fixed_easter);

    // Validate the effective template after applying overrides. The kernel
    // otherwise omits fixed effects on unselected or tested terms.
    const bool retain_days = !cal.automatic && !terms.test_days;
    if (!fit.fixed_td.empty() && (!retain_days || terms.trading_days == TD::None))
        throw py::value_error("fixed_td requires retained trading days without testing or automatic selection");
    if (fit.fixed_lp && (!retain_days || !terms.leap_year))
        throw py::value_error("fixed_lp requires a retained period effect without testing or automatic selection");
    if (fit.fixed_easter && (!terms.easter || terms.test_easter))
        throw py::value_error("fixed_easter requires an enabled Easter term with easter_test disabled");
}

inline void seats(const py::dict& opts, kalos::TramoSeatsControl& control) {
    read(opts, "ma_boundary", control.xl);
    read(opts, "trend_boundary", control.rmod);
    read(opts, "seas_boundary", control.smod);
    read(opts, "seas_boundary_unique", control.smod_pi);
    read(opts, "seas_tolerance", control.epsphi);
    if (opts.contains("bias") && !opts["bias"].cast<bool>())
        control.bias = kalos::seats_bias_correction::none;
    if (opts.contains("algorithm") && opts["algorithm"].cast<std::string>() == "KalmanSmoother")
        control.method = kalos::seats_components_method::kalman_smoother;
    if (opts.contains("approximation")) {
        const auto mode = opts["approximation"].cast<std::string>();
        if (mode == "None") control.mode = kalos::seats_approx_mode::none;
        if (mode == "Noisy") control.mode = kalos::seats_approx_mode::noisy;
    }
}

inline kalos::TramoOutlierKind outlier(const std::string& code) {
    using Kind = kalos::TramoOutlierKind;
    if (code == "AO") return Kind::Ao;
    if (code == "LS") return Kind::Ls;
    if (code == "TC") return Kind::Tc;
    if (code == "SO") return Kind::So;
    throw py::value_error("unknown TRAMO outlier type");
}

inline Controls controls(const py::dict& opts, const std::string& preset, const std::vector<double>& series,
                         int year, int period, int frequency, int backcast, int forecast) {
    Controls result;
    auto& fit = result.fit;
    if (opts.contains("calendar") || opts.contains("regressors"))
        fit.calendar = kalos::tramo_template_calendar(preset);
    if (opts.contains("calendar")) calendar(opts["calendar"].cast<py::dict>(), fit);
    if (opts.contains("regressors")) {
        auto design = std::make_shared<kalos::TramoRegressors>();
        design->first_period = 1LL * year * frequency + period - 1 - backcast;
        read(opts, "regressors", design->columns);
        for (const auto& col : design->columns)
            if (col.size() != series.size() + backcast + forecast)
                throw py::value_error("regressors must cover backcasts, observations and forecasts");
        read(opts, "unallocated", design->unallocated);
        if (opts.contains("unallocated") && design->unallocated.size() != design->columns.size())
            throw py::value_error("expected one allocation flag per TRAMO regressor");
        fit.calendar->terms.regressors = std::move(design);
    } else if (opts.contains("unallocated")) throw py::value_error("unallocated requires regressors");
    if (fit.calendar) {
        const auto& terms = fit.calendar->terms;
        if (static_cast<std::size_t>(terms.tested_td) > terms.regressor_count() ||
            (terms.tested_td && terms.stock_day))
            throw py::value_error("tested_td requires external regressors and excludes stock_day");
    }
    if (opts.contains("seats")) seats(opts["seats"].cast<py::dict>(), result.seats);
    read(opts, "fixed_drift", result.seats.fixed_drift);
    read(opts, "fixed_effect", fit.fixed_effect);
    if (opts.contains("unallocated_effect")) {
        // SEATS retains unallocated effects. Start with the original input
        // to avoid a divide/multiply round trip on the logarithmic scale.
        const auto retained = opts["unallocated_effect"].cast<std::vector<double>>();
        if (retained.size() != series.size() || (!fit.fixed_effect.empty() && fit.fixed_effect.size() != series.size()))
            throw py::value_error("fixed effects must match the observation domain");
        result.seats.original_series = series;
        auto& allocated = result.seats.allocated_effect;
        allocated = fit.fixed_effect;
        if (allocated.empty()) allocated.resize(series.size());
        for (std::size_t i = 0; i < series.size(); ++i) allocated[i] -= retained[i];
    }
    if (opts.contains("orders")) {
        const auto o = opts["orders"].cast<std::array<int, 6>>();
        fit.orders = kalos::TramoOrders{o[0], o[1], o[2], o[3], o[4], o[5]};
    }
    read(opts, "mean", fit.mean);
    if (opts.contains("transform")) {
        const auto kind = opts["transform"].cast<std::string>();
        using Transform = kalos::tramo_transform_function;
        if (kind == "auto") fit.transform = Transform::automatic;
        else if (kind == "log") fit.transform = Transform::log;
        else if (kind == "none") fit.transform = Transform::none;
        else throw py::value_error("unknown TRAMO transformation");
    }
    if (opts.contains("fixed_parameters")) fit.fixed_parameters = fixed_coefficients(opts["fixed_parameters"]);
    read(opts, "initial_parameters", fit.initial_parameters);
    read(opts, "precision", fit.precision);
    read(opts, "unit_root_limit", fit.unit_root_limit);
    read(opts, "fct", fit.fct);
    read(opts, "robust_transform", fit.transform_outliers);
    read(opts, "ml_outliers", fit.outliers_ml);
    read(opts, "ami_compare", fit.ami_compare);
    read(opts, "accept_airline", fit.accept_airline);
    read(opts, "pcr", fit.pcr);
    read(opts, "tsig", fit.tsig);
    read(opts, "reduce_va", fit.reduce_va);
    read(opts, "cancel", fit.cancel);
    read(opts, "ub1", fit.ub1);
    read(opts, "ub2", fit.ub2);
    read(opts, "allow_endpoint_gaps", fit.allow_endpoint_gaps);
    read(opts, "critical_value", fit.critical_value);
    read(opts, "tcrate", fit.tcrate);
    if (opts.contains("outlier_types")) {
        fit.outlier_types.emplace();
        for (const auto item : opts["outlier_types"])
            fit.outlier_types->push_back(outlier(item.cast<std::string>()));
    }
    if (opts.contains("estimation")) {
        const auto span = opts["estimation"].cast<std::array<int, 2>>();
        fit.estimation_begin = span[0];
        fit.estimation_end = span[1];
    }
    if (opts.contains("detection")) {
        const auto span = opts["detection"].cast<std::vector<int>>();
        if (span.empty()) fit.detection_end = 0;
        else if (span.size() == 2) {
            fit.detection_begin = span[0];
            fit.detection_end = span[1];
        } else throw py::value_error("invalid TRAMO detection span");
    }
    if (opts.contains("outliers")) {
        for (const auto item : opts["outliers"]) {
            const auto term = item.cast<py::dict>();
            const int pos = term["position"].cast<int>();
            if (pos >= fit.estimation_begin && (fit.estimation_end == -1 || pos < fit.estimation_end))
                fit.outliers.emplace_back(pos, outlier(term["type"].cast<std::string>()));
        }
    }
    return result;
}
}  // namespace pykalos_tramo
