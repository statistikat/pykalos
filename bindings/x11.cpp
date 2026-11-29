#include "records.hpp"
#include "x11_options.hpp"
#include <kalos/x11_filters.hpp>
#include <kalos/x11_musgrave.hpp>
#include <kalos/x11_mean_endpoints.hpp>
#include <kalos/x11_seasonal_endpoints.hpp>
#include <kalos/x11_seasonal_processing.hpp>
#include <kalos/x11_trend_selection.hpp>
#include <kalos/x11_seasonal_plan.hpp>
#include <kalos/x11_msr.hpp>
#include <kalos/x11_msr_selection.hpp>
#include <kalos/x11_normalization.hpp>
#include <kalos/x11_initial.hpp>
#include <kalos/x11_selection_pass.hpp>

namespace {
using namespace pykalos_records;
using namespace kalos;
using pykalos_records::record;

const char* label(X11SeasonalRowMethod value) {
    switch (value) {
        case X11SeasonalRowMethod::stable: return "stable";
        case X11SeasonalRowMethod::symmetric: return "symmetric";
        case X11SeasonalRowMethod::left: return "left";
        case X11SeasonalRowMethod::right: return "right";
        case X11SeasonalRowMethod::short_mean: return "short_mean";
    }
    throw std::logic_error("invalid X11SeasonalRowMethod");
}

const char* label(X11SeasonalSelectionReason value) {
    switch (value) {
        case X11SeasonalSelectionReason::requested_filter: return "requested_filter";
        case X11SeasonalSelectionReason::requested_stable: return "requested_stable";
        case X11SeasonalSelectionReason::short_span: return "short_span";
        case X11SeasonalSelectionReason::short_3x15_span: return "short_3x15_span";
        case X11SeasonalSelectionReason::insufficient_endpoint_support: return "insufficient_endpoint_support";
    }
    throw std::logic_error("invalid X11SeasonalSelectionReason");
}

const char* label(X11TrendSelectionStatus value) {
    switch (value) {
        case X11TrendSelectionStatus::available: return "available";
        case X11TrendSelectionStatus::insufficient_observations: return "insufficient_observations";
        case X11TrendSelectionStatus::missing_observations: return "missing_observations";
        case X11TrendSelectionStatus::nonpositive_relative_input: return "nonpositive_relative_input";
        case X11TrendSelectionStatus::nonpositive_relative_trend: return "nonpositive_relative_trend";
        case X11TrendSelectionStatus::undefined_ic_ratio: return "undefined_ic_ratio";
        case X11TrendSelectionStatus::numerical_range: return "numerical_range";
    }
    throw std::logic_error("invalid X11TrendSelectionStatus");
}

const char* label(X11SeasonalResolution value) {
    switch (value) {
        case X11SeasonalResolution::fixed: return "fixed_choice";
        case X11SeasonalResolution::x11default_initial: return "x11default_initial";
        case X11SeasonalResolution::x11default_final: return "x11default_final";
        case X11SeasonalResolution::msr_initial: return "msr_initial";
        case X11SeasonalResolution::msr_preliminary: return "msr_preliminary_final";
        case X11SeasonalResolution::msr_mixed: return "msr_mixed_request";
        case X11SeasonalResolution::requires_msr: return "requires_msr";
    }
    throw std::logic_error("invalid X11SeasonalResolution");
}

const char* label(X11MsrStatus value) {
    switch (value) {
        case X11MsrStatus::available: return "available";
        case X11MsrStatus::insufficient_observations: return "insufficient_observations";
        case X11MsrStatus::missing_observations: return "missing_observations";
        case X11MsrStatus::nonpositive_relative_component: return "nonpositive_relative_component";
        case X11MsrStatus::undefined_msr: return "undefined_msr";
        case X11MsrStatus::numerical_range: return "numerical_range";
        case X11MsrStatus::incomplete_phases: return "incomplete_phases";
    }
    throw std::logic_error("invalid X11MsrStatus");
}

const char* label(X11MsrPilotStatus value) {
    switch (value) {
        case X11MsrPilotStatus::available: return "available";
        case X11MsrPilotStatus::insufficient_observations: return "insufficient_observations";
        case X11MsrPilotStatus::missing_observations: return "missing_observations";
        case X11MsrPilotStatus::nonpositive_relative_input: return "nonpositive_relative_input";
        case X11MsrPilotStatus::numerical_range: return "numerical_range";
    }
    throw std::logic_error("invalid X11MsrPilotStatus");
}

const char* label(X11MsrBand value) {
    switch (value) {
        case X11MsrBand::unavailable: return "unavailable";
        case X11MsrBand::s3x3: return "s3x3";
        case X11MsrBand::lower_gap: return "lower_gap";
        case X11MsrBand::s3x5: return "s3x5";
        case X11MsrBand::upper_gap: return "upper_gap";
        case X11MsrBand::s3x9: return "s3x9";
    }
    throw std::logic_error("invalid X11MsrBand");
}

const char* label(X11MsrSelectionStatus value) {
    switch (value) {
        case X11MsrSelectionStatus::available: return "available";
        case X11MsrSelectionStatus::missing_observations: return "missing_observations";
        case X11MsrSelectionStatus::nonpositive_relative_input: return "nonpositive_relative_input";
        case X11MsrSelectionStatus::undefined_msr: return "undefined_msr";
        case X11MsrSelectionStatus::numerical_range: return "numerical_range";
        case X11MsrSelectionStatus::incomplete_table: return "incomplete_table";
        case X11MsrSelectionStatus::budget_exhausted: return "budget_exhausted";
    }
    throw std::logic_error("invalid X11MsrSelectionStatus");
}

const char* label(X11MsrSelectionReason value) {
    switch (value) {
        case X11MsrSelectionReason::unavailable: return "unavailable";
        case X11MsrSelectionReason::decisive_ratio: return "decisive_ratio";
        case X11MsrSelectionReason::insufficient_initial_history: return "insufficient_initial_history";
        case X11MsrSelectionReason::insufficient_remaining_history: return "insufficient_remaining_history";
        case X11MsrSelectionReason::five_year_cap: return "five_year_cap";
        case X11MsrSelectionReason::iteration_budget: return "iteration_budget";
    }
    throw std::logic_error("invalid X11MsrSelectionReason");
}

const char* label(X11NormalizationRule value) {
    switch (value) {
        case X11NormalizationRule::nearest: return "nearest";
        case X11NormalizationRule::requested_stable: return "requested_stable";
        case X11NormalizationRule::short_span: return "short_span";
        case X11NormalizationRule::short_3x15_span: return "short_3x15_span";
    }
    throw std::logic_error("invalid X11NormalizationRule");
}

py::dict record(const X11FilterDefinition& value) {
    py::dict out;
    out["weights"] = value.weights;
    out["offsets"] = value.offsets;
    out["radius"] = value.radius;
    return out;
}

py::dict record(const X11MeanEndpointResult& value) {
    py::dict out;
    out["values"] = record(value.values);
    out["left_mean"] = value.left_mean;
    out["right_mean"] = value.right_mean;
    out["left_missing"] = value.left_missing;
    out["right_missing"] = value.right_missing;
    return out;
}

py::dict record(const X11SeasonalProcessing& value) {
    py::dict out;
    out["values"] = record(value.values);
    out["selected_filters"] = value.selected_filters;
    out["phase_lengths"] = value.phase_lengths;
    out["reasons"] = convert_each(value.reasons, [](const auto& v) { return label(v); });
    out["row_methods"] = convert_each(value.row_methods, [](const auto& v) { return label(v); });
    out["available"] = value.available;
    return out;
}

py::dict record(const X11TrendSelection& value) {
    py::dict out;
    out["status"] = label(value.status);
    out["pilot_length"] = value.pilot_length;
    out["selected_length"] = value.selected_length;
    out["pilot_count"] = value.pilot_count;
    out["change_count"] = value.change_count;
    out["trend_mean_change"] = value.trend_mean_change;
    out["irregular_mean_change"] = value.irregular_mean_change;
    out["raw_ic_ratio"] = value.raw_ic_ratio;
    out["comparison_ic_ratio"] = value.comparison_ic_ratio;
    out["endpoint_ic_ratio"] = value.endpoint_ic_ratio;
    return out;
}

py::dict record(const X11SeasonalPlan& value) {
    py::dict out;
    out["base_filters"] = value.base_filters;
    out["resolutions"] = convert_each(value.resolutions, [](const auto& v) { return label(v); });
    out["global_msr"] = value.global_msr;
    out["requires_msr"] = value.requires_msr;
    return out;
}

py::dict record(const X11MsrComponent& value) {
    py::dict out;
    out["raw_mean"] = value.raw_mean;
    out["corrected_mean"] = value.corrected_mean;
    out["correction"] = value.correction;
    out["status"] = convert_each(value.status, [](const auto& v) { return label(v); });
    out["global_mean"] = value.global_mean;
    return out;
}

py::dict record(const X11MsrTable& value) {
    py::dict out;
    out["observations"] = value.observations;
    out["changes"] = value.changes;
    out["seasonal"] = record(value.seasonal);
    out["irregular"] = record(value.irregular);
    out["ratios"] = value.ratios;
    out["phase_status"] = convert_each(value.phase_status, [](const auto& v) { return label(v); });
    out["global_msr"] = value.global_msr;
    out["status"] = label(value.status);
    return out;
}

py::dict record(const X11MsrPilot& value) {
    py::dict out;
    out["status"] = label(value.status);
    out["seasonal"] = record(value.seasonal);
    out["irregular"] = record(value.irregular);
    return out;
}

py::dict record(const X11MsrAttempt& value) {
    py::dict out;
    out["count"] = value.count;
    out["years_removed"] = value.years_removed;
    out["global_msr"] = value.global_msr;
    out["band"] = label(value.band);
    out["status"] = label(value.status);
    return out;
}

py::dict record(const X11MsrSelection& value) {
    py::dict out;
    out["status"] = label(value.status);
    out["reason"] = label(value.reason);
    out["selected_filter"] = value.selected_filter;
    out["first_period"] = value.first_period;
    out["using_default"] = value.using_default;
    out["has_table"] = value.has_table;
    out["estimation_count"] = value.estimation_count;
    out["partial_year_trim"] = value.partial_year_trim;
    out["calendar_count"] = value.calendar_count;
    out["final_count"] = value.final_count;
    out["attempts"] = convert_each(value.attempts, [](const auto& v) { return record(v); });
    out["pilot"] = record(value.pilot);
    out["table"] = record(value.table);
    return out;
}

py::dict record(const X11SeasonalNormalization& value) {
    py::dict out;
    out["values"] = record(value.values);
    out["normalization"] = record(value.normalization);
    out["rules"] = convert_each(value.rules, [](const auto& v) { return label(v); });
    out["normalization_sources"] = value.normalization_sources;
    out["output_sources"] = value.output_sources;
    return out;
}

py::dict record(const X11InitialAdditive& value) {
    py::dict out;
    out["input"] = record(value.input);
    out["trend"] = record(value.trend);
    out["seasonal_irregular"] = record(value.seasonal_irregular);
    out["irregular"] = record(value.irregular);
    out["seasonal"] = record(value.seasonal);
    out["normalization"] = record(value.normalization);
    out["drop"] = value.drop;
    out["first_period"] = value.first_period;
    return out;
}


template<class Round>
py::dict correction_round(const Round& round) {
    return py::dict("detection"_a=record(round.detection), "analysis_position"_a=round.analysis_position,
                    "policy"_a=pykalos_options::sigma_name(round.policy), "sigma_weights"_a=round.sigma.weights,
                    "replacements"_a=round.replacements.replacements, "corrections"_a=round.replacements.correction_factors);
}

py::dict record(const X11TrendStage& stage) {
    const char* status = stage.status == X11TrendStageStatus::selected ? "selected" :
                         stage.status == X11TrendStageStatus::fixed ? "fixed" : "unsupported";
    return py::dict("status"_a=status, "length"_a=stage.length, "ic_ratio"_a=stage.ic_ratio);
}

py::dict record(const X11BPass& pass) {
    py::dict tables;
    tables["B1"] = record(pass.b1);
    tables["B2"] = record(pass.b2);
    tables["B3"] = record(pass.b3);
    tables["B4"] = record(pass.b4);
    tables["B4a"] = record(pass.b4a);
    tables["B4anorm"] = record(pass.b4anorm);
    tables["B4d"] = record(pass.b4d);
    tables["B4g"] = record(pass.b4g);
    tables["B5"] = record(pass.b5);
    tables["B6"] = record(pass.b6);
    tables["B7"] = record(pass.b7);
    tables["B8"] = record(pass.b8);
    tables["B9"] = record(pass.b9);
    tables["B9g"] = record(pass.b9g);
    tables["B10"] = record(pass.b10);
    tables["B11"] = record(pass.b11);
    tables["B13"] = record(pass.b13);
    tables["B17"] = record(pass.b17);
    tables["B20"] = record(pass.b20);
    py::dict out("tables"_a=tables, "initial_filters"_a=pass.initial_filters, "final_filters"_a=pass.final_filters,
                 "trend_length"_a=pass.trend_length, "status"_a=pass.status, "drop"_a=pass.b2drop);
    out["rounds"] = convert_each(pass.rounds, [](const auto& r) { return correction_round(r); });
    return out;
}

py::dict record(const X11CPass& pass) {
    py::dict tables;
    tables["C1"] = record(pass.c1);
    tables["C2"] = record(pass.c2);
    tables["C4"] = record(pass.c4);
    tables["C5"] = record(pass.c5);
    tables["C5a"] = record(pass.c5a);
    tables["C6"] = record(pass.c6);
    tables["C7"] = record(pass.c7);
    tables["C9"] = record(pass.c9);
    tables["C10"] = record(pass.c10);
    tables["C10a"] = record(pass.c10a);
    tables["C11"] = record(pass.c11);
    tables["C13"] = record(pass.c13);
    tables["C17"] = record(pass.c17);
    tables["C20"] = record(pass.c20);
    py::dict out("tables"_a=tables, "initial_filters"_a=pass.initial_filters, "final_filters"_a=pass.final_filters,
                 "trend_length"_a=pass.trend_length, "status"_a=pass.status, "drop"_a=pass.c2drop);
    out["round"] = correction_round(pass.round);
    out["reference_series"] = record(pass.reference_series);
    return out;
}

py::dict record(const X11DPass& pass) {
    py::dict tables;
    tables["D1"] = record(pass.d1);
    tables["D2"] = record(pass.d2);
    tables["D4"] = record(pass.d4);
    tables["D5"] = record(pass.d5);
    tables["D6"] = record(pass.d6);
    tables["D7"] = record(pass.d7);
    tables["D8"] = record(pass.d8);
    tables["D9"] = record(pass.d9);
    tables["D9bis"] = record(pass.d9bis);
    tables["D9_g_bis"] = tables["D9bis"];
    tables["D10"] = record(pass.d10);
    tables["D10bis"] = record(pass.d10bis);
    tables["D11"] = record(pass.d11);
    tables["D11bis"] = record(pass.d11bis);
    tables["D12"] = record(pass.d12);
    tables["D13"] = record(pass.d13);
    py::dict out("tables"_a=tables, "initial_filters"_a=pass.initial_filters, "final_filters"_a=pass.final_filters,
                 "trend_length"_a=pass.trend_length, "status"_a=pass.status, "drop"_a=pass.d2drop);
    const auto& msr = pass.msr_table;
    out["msr_table"] = py::dict("counts"_a=msr.counts, "msr"_a=msr.msr, "global_msr"_a=msr.global_msr,
        "mean_seasonal_evolutions"_a=msr.mean_seasonal_evolutions, "mean_irregular_evolutions"_a=msr.mean_irregular_evolutions);
    out["seas_filter"] = pass.seas_filter;
    out["d7_henderson_length"] = pass.d7_henderson_length;
    out["final_henderson_length"] = pass.final_henderson_length;
    out["msr_iterations"] = pass.msr_iterations;
    return out;
}
} // namespace

py::dict selection_record(const kalos::X11SelectionPass& selection) {
    const auto& msr = selection.msr;
    auto decision = py::dict("engaged"_a=msr.engaged, "status"_a=label(msr.status), "reason"_a=label(msr.reason),
        "iterations"_a=msr.iterations, "using_default"_a=msr.using_default, "global_msr"_a=msr.global_msr,
        "selected_filter"_a=msr.selected_filter, "policy"_a=pykalos_options::msr_policy_name(msr.policy),
        "attempts"_a=convert_each(msr.attempts, [](const auto& r) { return record(r); }));
    auto out = py::dict("status"_a=selection.status, "initial_filters"_a=selection.initial_filters,
        "final_filters"_a=selection.final_filters, "trend_length"_a=selection.final.length, "msr"_a=decision,
        "initial_plan"_a=record(selection.initial_plan), "final_plan"_a=record(selection.final_plan),
        "stages"_a=py::dict("b7"_a=record(selection.b7), "c7"_a=record(selection.c7),
                            "d7"_a=record(selection.d7), "final"_a=record(selection.final)));
    if (selection.status == "available") {
        out["b"] = record(selection.b);
        out["c"] = record(selection.c);
        out["d"] = record(selection.d);
    }
    return out;
}

namespace {
MaskedSeries masked(const std::vector<std::optional<double>>& series) {
    MaskedSeries result;
    for (const auto& entry : series) {
        const bool missing = !entry || std::isnan(*entry);
        result.values.push_back(missing ? 0.0 : *entry);
        result.missing.push_back(missing);
    }
    result.validate();
    return result;
}
}

void bind_x11(py::module_& m) {
    py::enum_<X11FilterKind>(m, "_FilterKind").value("trend", X11FilterKind::trend)
        .value("seasonal", X11FilterKind::seasonal).value("henderson", X11FilterKind::henderson);
    m.def("_filter_spec", [](X11FilterKind kind, int frequency, int length) {
        return record(x11_filter_definition(kind, frequency, length));
    });
    m.def("_symmetric", [](const std::vector<std::optional<double>>& series, X11FilterKind kind, int frequency, int length) {
        return record(x11_symmetric_filter(masked(series), kind, frequency, length));
    });
    m.def("_musgrave_spec", [](int frequency, int length, int available, bool left, double ratio) {
        return record(x11_musgrave_definition(frequency, length, available, left ? X11EndpointSide::left : X11EndpointSide::right, ratio));
    });
    m.def("_musgrave", [](const std::vector<std::optional<double>>& series, int frequency, int length, double ratio) {
        return record(x11_musgrave_filter(masked(series), frequency, length, ratio));
    });
    m.def("_mean_endpoints", [](const std::vector<std::optional<double>>& series, int frequency) {
        return record(x11_mean_endpoints(masked(series), frequency));
    });
    m.def("_seasonal_spec", [](int frequency, int length, int available, bool left) {
        return record(x11_seasonal_endpoint_definition(frequency, length, available, left ? X11SeasonalSide::left : X11SeasonalSide::right));
    });
    m.def("_seasonal_endpoints", [](const std::vector<std::optional<double>>& series, int frequency, int length) {
        return record(x11_seasonal_endpoints(masked(series), frequency, length));
    });
    m.def("_seasonal_process", [](const std::vector<std::optional<double>>& series, int frequency, int start_period, const std::vector<int>& filters, bool reject) {
        return record(x11_seasonal_process(masked(series), frequency, start_period, filters, reject ? X11ShortSeriesPolicy::reject : X11ShortSeriesPolicy::x11));
    });
    m.def("_henderson_select", &x11_henderson_select);
    m.def("_henderson_ratio", &x11_henderson_default_ratio);
    m.def("_trend_select", [](const std::vector<std::optional<double>>& series, int frequency, bool relative, std::size_t backcasts, std::size_t forecasts) {
        return record(x11_trend_select(masked(series), frequency, relative ? X11ChangeMode::relative : X11ChangeMode::additive, backcasts, forecasts));
    });
    m.def("_seasonal_plan", [](int frequency, const std::vector<std::string>& names, int stage) {
        if (stage < 0 || stage > 5) throw std::invalid_argument("unknown seasonal stage");
        std::vector<X11SeasonalRequest> filters;
        for (const auto& name : names) filters.push_back(pykalos_options::seasonal_from_name(name));
        return record(x11_seasonal_plan(frequency, filters, static_cast<X11SeasonalStage>(stage)));
    });
    m.def("_msr_table", [](const std::vector<std::optional<double>>& series, const std::vector<std::optional<double>>& irregular, int frequency, int start_period, bool relative) {
        return record(x11_msr_table(masked(series), masked(irregular), frequency, start_period, relative ? X11MsrMode::relative : X11MsrMode::absolute));
    });
    m.def("_msr_policy", [](double ratio) {
        return label(x11_msr_band(ratio));
    });
    m.def("_msr_pilot", [](const std::vector<std::optional<double>>& series, int frequency, bool relative) {
        return record(x11_msr_pilot(masked(series), frequency, relative ? X11MsrMode::relative : X11MsrMode::absolute));
    });
    m.def("_msr_select", [](const std::vector<std::optional<double>>& series, int frequency, int start_period, bool relative, const std::string& name, std::size_t backcasts, std::size_t forecasts, std::size_t budget) {
        return record(x11_msr_select(masked(series), frequency, start_period, relative ? X11MsrMode::relative : X11MsrMode::absolute, pykalos_options::msr_from_name(name), backcasts, forecasts, budget));
    });
    m.def("_seasonal_normalize", [](const std::vector<std::optional<double>>& series, int frequency, int start_period, const std::vector<int>& filters, std::size_t extend) {
        return record(x11_seasonal_normalize(masked(series), frequency, start_period, filters, extend));
    });
    m.def("_initial_additive", [](const std::vector<std::optional<double>>& series, int frequency, int start_period, const std::vector<int>& filters) {
        return record(x11_initial_additive(masked(series), frequency, start_period, filters));
    });
}
