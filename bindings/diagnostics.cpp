#include "records.hpp"
#include <kalos/combined_seasonality.hpp>
#include <kalos/residual_trading_days_tests.hpp>
#include <kalos/tramo_differencing_battery.hpp>
#include <kalos/tramo_differencing_decision.hpp>
#include <kalos/tramo_model_builder.hpp>

namespace py = pybind11;
using namespace pybind11::literals;

void bind_diagnostics(py::module_& m) {
    m.def("_seasonal_spectral_peaks", [](const std::vector<double>& series, int period) -> std::optional<std::string> {
        if (period != 4 && period != 12) throw py::value_error("frequency must be 4 or 12");
        if (series.size() < (period == 4 ? 45u : 80u)) return std::nullopt;
        // The input is already on the diagnostic scale, so do not difference it.
        const auto tests = kalos::tramo_monthly_seasonal_tests(
            series, kalos::TramoSeasonalTestInput::residuals, period);
        if (tests.peaks.empty()) return std::nullopt;
        std::string result;
        for (const auto& peak : tests.peaks) {
            using kalos::PeakAr;
            using kalos::PeakTukey;
            if (peak.ar == PeakAr::undef || peak.tukey == PeakTukey::undef) return std::nullopt;
            if (!result.empty()) result += '.';
            result += peak.ar == PeakAr::A ? 'A' : peak.ar == PeakAr::a ? 'a' : '-';
            result += peak.tukey == PeakTukey::T ? 'T' : peak.tukey == PeakTukey::t ? 't' : '-';
        }
        return result;
    }, py::call_guard<py::gil_scoped_release>());
    m.def("_adjusted_seasonality", [](const std::vector<double>& series, int order, bool mean) {
        const auto tests = kalos::monthly_adjusted_seasonality(series, order, mean);
        auto test = [](const auto& item) { return py::dict("value"_a=item.value, "p_value"_a=item.p_value); };
        return py::dict("qs"_a=pykalos_records::convert_optional(tests.qs, test),
                        "seasonal_f"_a=pykalos_records::convert_optional(tests.seasonal_f, test));
    });
    m.def("_residual_trading_days_tests", [](const std::vector<double>& sa, const std::vector<double>& irr,
                                            int year, int month) {
        if (year < 1 || year > 9999 || month < 1 || month > 12)
            throw py::value_error("expected a valid monthly start in years 1 through 9999");
        const auto tests = kalos::residual_trading_days_tests(sa, year, month, irr, year, month);
        auto test = [](auto item) { return py::dict("value"_a=item.statistic, "pvalue"_a=item.p_value); };
        return py::dict("td-sa-all"_a=test(tests.sa_all), "td-sa-last"_a=test(tests.sa_last),
                        "td-i-all"_a=test(tests.irregular_all), "td-i-last"_a=test(tests.irregular_last));
    });
    m.def("_tramo_prepare_model", [](std::vector<double> values, const std::string& name,
                                     int year, int month, int frequency) {
        const auto* spec = kalos::tramo_template(name);
        if (!spec) throw py::value_error("unknown TRAMO template");
        kalos::tramo_build_request request;
        request.values = std::move(values);
        request.start_year = year;
        request.start_month = month;
        request.annual_frequency = frequency;
        request.using_auto_model = spec->using_auto_model;
        request.transform_function = spec->transform_function;
        request.transform_adjust = spec->transform_adjust;
        request.arima = spec->arima;
        request.mean = spec->mean;
        request.trading_days = spec->trading_days;
        request.easter = spec->easter;
        request.delta_tc = spec->delta_tc;
        const auto result = kalos::build_tramo_model(request);
        const auto& a = result.arima;
        py::list variables;
        for (const auto& var : result.variables) variables.append(var.name);
        return py::dict("template"_a=spec->name, "automatic_model"_a=spec->using_auto_model,
            "log"_a=result.log_transformation, "mean"_a=result.mean, "period"_a=a.period,
            "orders"_a=py::dict("p"_a=a.phi.size(), "d"_a=a.d, "q"_a=a.theta.size(),
                                "bp"_a=a.bphi.size(), "bd"_a=a.bd, "bq"_a=a.btheta.size()),
            "missing"_a=result.missing, "interpolated"_a=result.interpolated,
            "variables"_a=variables, "warnings"_a=result.warnings);
    });
    m.def("_tramo_differencing", [](std::vector<double> series, int frequency, const std::array<int,6>& orders,
                                    bool mean, bool log, bool seasonal, bool initial_round) {
        kalos::TramoDifferencingRequest r;
        r.series = std::move(series);
        r.period = frequency;
        std::tie(r.p0,r.d0,r.q0,r.bp0,r.bd0,r.bq0) = std::make_tuple(orders[0],orders[1],orders[2],orders[3],orders[4],orders[5]);
        r.mean0 = mean;
        r.log_input = log;
        r.seasonal = seasonal;
        r.initial_round = initial_round;
        const auto d = kalos::decide_tramo_differencing(r);
        using Result = kalos::TramoDifferencingDecision::Result;
        const char* status = d.result == Result::Changed ? "Changed" : d.result == Result::Unchanged ? "Unchanged" : "Unprocessed";
        return py::dict("decision"_a=status, "orders"_a=py::dict("p"_a=d.spec_p, "d"_a=d.spec_d,
            "q"_a=d.spec_q, "bp"_a=d.spec_bp, "bd"_a=d.spec_bd, "bq"_a=d.spec_bq),
            "mean"_a=d.mean, "mean_correction"_a=d.mean_correction, "tmean"_a=d.tmean,
            "default_model"_a=d.default_model, "selection_failed"_a=d.selection_failed,
            "airline_applied"_a=d.airline_applied, "events"_a=d.events);
    });
}
