#pragma once
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <map>
#include <string>
#include <variant>
#include <vector>
#include "kalos/x11_selection_pass.hpp"

namespace pykalos_options {
inline const char* mode_name(kalos::X11DecompositionMode m) {
    using M = kalos::X11DecompositionMode;
    switch (m) {
        case M::additive: return "additive";
        case M::multiplicative: return "multiplicative";
        case M::log_additive: return "log_additive";
        case M::pseudo_additive: return "pseudo_additive";
    }
    return "additive";
}

inline const char* sigma_name(kalos::X11SigmaPolicy p) {
    return p == kalos::X11SigmaPolicy::accurate ? "accurate" : "legacy";
}

inline const char* msr_policy_name(kalos::X11MsrIterationPolicy p) {
    return p == kalos::X11MsrIterationPolicy::x11_five_year_cap ? "x11_five_year_cap" : "jdplus";
}

inline const char* seasonal_name(kalos::X11SeasonalRequest r) {
    switch (r) {
        case kalos::X11SeasonalRequest::stable: return "stable";
        case kalos::X11SeasonalRequest::s3x1: return "s3x1";
        case kalos::X11SeasonalRequest::s3x3: return "s3x3";
        case kalos::X11SeasonalRequest::s3x5: return "s3x5";
        case kalos::X11SeasonalRequest::s3x9: return "s3x9";
        case kalos::X11SeasonalRequest::s3x15: return "s3x15";
        case kalos::X11SeasonalRequest::x11default: return "x11default";
        case kalos::X11SeasonalRequest::msr: return "msr";
    }
    return "stable";
}

inline kalos::X11DecompositionMode mode_from_name(const std::string& s) {
    using M = kalos::X11DecompositionMode;
    if (s == "additive" || s == "undefined") return M::additive;
    if (s == "multiplicative") return M::multiplicative;
    if (s == "log_additive") return M::log_additive;
    if (s == "pseudo_additive") return M::pseudo_additive;
    throw pybind11::value_error("unknown decomposition mode: " + s);
}

inline kalos::X11SeasonalRequest seasonal_from_name(const std::string& s) {
    using R = kalos::X11SeasonalRequest;
    if (s == "stable") return R::stable;
    if (s == "s3x1") return R::s3x1;
    if (s == "s3x3") return R::s3x3;
    if (s == "s3x5") return R::s3x5;
    if (s == "s3x9") return R::s3x9;
    if (s == "s3x15") return R::s3x15;
    if (s == "x11default") return R::x11default;
    if (s == "msr") return R::msr;
    throw pybind11::value_error("unknown seasonal request: " + s);
}

inline kalos::X11SigmaPolicy sigma_from_name(const std::string& value) {
    if (value == "legacy") return kalos::X11SigmaPolicy::legacy;
    if (value == "accurate") return kalos::X11SigmaPolicy::accurate;
    throw pybind11::value_error("unknown sigma policy: " + value);
}

inline kalos::X11MsrIterationPolicy msr_from_name(const std::string& value) {
    if (value == "jdplus") return kalos::X11MsrIterationPolicy::jdplus;
    if (value == "x11_five_year_cap") return kalos::X11MsrIterationPolicy::x11_five_year_cap;
    throw pybind11::value_error("unknown msr policy: " + value);
}

// Keep only explicitly supplied options for a subsequent structure refresh.
// Batch jobs must own their inputs without retaining any Python objects.
using X11Overrides = std::map<std::string, std::variant<bool, std::string, std::vector<int>>>;

inline X11Overrides apply_x11_options(kalos::X11Options& options, const pybind11::dict& control) {
    using namespace kalos;
    X11Overrides echo;
    for (auto key : {"seasonal_component", "exclude_forecasts"}) {
        if (!control.contains(key)) continue;
        const bool value = control[key].cast<bool>();
        echo[key] = value;
        if (std::string(key) == "seasonal_component") options.seasonal = value;
        else options.exclude_forecasts = value;
    }
    if (control.contains("calendar_sigma")) {
        const auto s = control["calendar_sigma"].cast<std::string>();
        if (s == "none") options.calendar_sigma = X11CalendarSigma::none;
        else if (s == "all") options.calendar_sigma = X11CalendarSigma::all;
        else if (s == "select") options.calendar_sigma = X11CalendarSigma::select;
        else if (s == "signif") options.calendar_sigma = X11CalendarSigma::signif;
        else throw pybind11::value_error("unknown calendar_sigma policy: " + s);
        echo["calendar_sigma"] = s;
    }
    if (control.contains("bias")) {
        const auto s = control["bias"].cast<std::string>();
        if (s == "ratio") options.bias = X11BiasCorrection::ratio;
        else if (s == "legacy") options.bias = X11BiasCorrection::legacy;
        else if (s == "smooth") options.bias = X11BiasCorrection::smooth;
        else throw pybind11::value_error("unknown X-11 bias correction: " + s);
        echo["bias"] = s;
    }
    if (control.contains("sigma_groups")) {
        options.sigma_groups = control["sigma_groups"].cast<std::vector<int>>();
        echo["sigma_groups"] = options.sigma_groups;
        if (options.sigma_groups.empty() ||
            std::any_of(options.sigma_groups.begin(), options.sigma_groups.end(),
                        [](int i) { return i != 1 && i != 2; }))
            throw pybind11::value_error("sigma_groups must contain only 1 and 2");
    }
    if ((options.calendar_sigma == X11CalendarSigma::select) != !options.sigma_groups.empty())
        throw pybind11::value_error("sigma_groups and calendar_sigma='select' must be supplied together");
    return echo;
}
}  // namespace pykalos_options
