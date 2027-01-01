#include "x11_options.hpp"
#include <kalos/calendar_generation.hpp>
#include <kalos/detail/ssq_deviances.hpp>
#include <kalos/estimation_control.hpp>
#include <kalos/outlier_scoring.hpp>
#include <kalos/x13_allocation.hpp>
#include <kalos/x13_automatic.hpp>
#include <kalos/x13_estimated_calendar.hpp>
#include <pybind11/stl.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <optional>
#include <stdexcept>
#include <utility>

namespace py = pybind11;
namespace {
using namespace kalos;
using Vector = std::vector<double>;

struct LockedModel {
    std::array<int, 6> orders;
    std::optional<std::array<int, 2>> estimation;
    std::vector<std::optional<double>> fixed_coefficients;
    bool log, mean, leap_column, leap_adjust;
    int clustering, easter, backcast, forecast, trend;
    double tcrate, lower, upper;
    std::vector<int> positions, types;
    std::vector<X11SeasonalRequest> seasonal;
    X11DecompositionMode mode;
    X11SigmaPolicy sigma;
    X11MsrIterationPolicy msr;
    X11Options options;
};

LockedModel read_model(const py::dict& spec) {
    using namespace pykalos_options;
    LockedModel model{};
    const auto orders = spec["orders"].cast<py::dict>();
    const auto calendar = spec["calendar"].cast<py::dict>();
    const auto x11 = spec["x11"].cast<py::dict>();
    std::size_t i = 0;
    for (const auto* key : {"p", "d", "q", "bp", "bd", "bq"})
        model.orders[i++] = orders[key].cast<int>();
    if (spec.contains("estimation"))
        model.estimation = spec["estimation"].cast<std::array<int, 2>>();
    if (spec.contains("fixed_coefficients"))
        model.fixed_coefficients = spec["fixed_coefficients"].cast<std::vector<std::optional<double>>>();
    model.log = spec["log"].cast<bool>();
    model.mean = spec["mean"].cast<bool>();
    model.tcrate = spec["tcrate"].cast<double>();
    model.positions = spec["positions"].cast<std::vector<int>>();
    model.types = spec["types"].cast<std::vector<int>>();
    model.clustering = calendar["clustering"].cast<int>();
    model.easter = calendar["easter_duration"].cast<int>();
    model.leap_column = calendar["leap_column"].cast<bool>();
    model.leap_adjust = calendar["leap_adjust"].cast<bool>();
    model.backcast = x11["backcast"].cast<int>();
    model.forecast = x11["forecast"].cast<int>();
    model.trend = x11["trend_length"].cast<int>();
    for (const auto& name : x11["seasonal"].cast<std::vector<std::string>>())
        model.seasonal.push_back(seasonal_from_name(name));
    model.mode = x11.contains("mode") ? mode_from_name(x11["mode"].cast<std::string>()) :
        model.log ? X11DecompositionMode::multiplicative : X11DecompositionMode::additive;
    model.sigma = sigma_from_name(x11["sigma"].cast<std::string>());
    model.msr = msr_from_name(x11["msr_policy"].cast<std::string>());
    model.lower = x11["lower_sigma"].cast<double>();
    model.upper = x11["upper_sigma"].cast<double>();
    if (x11.contains("control"))
        apply_x11_options(model.options, x11["control"].cast<py::dict>());
    return model;
}

struct RefreshResult {
    std::array<Vector, 4> blocks;
    Vector regression, adjusted;
};

// Estimate the same fixed design as rkalos's external_regarima. Differencing
// precedes the stationary likelihood, including for calendar and outlier terms.
RefreshResult estimate(const Vector& response, const X13PreadjustInput& pre,
                       const LockedModel& model, int frequency) {
    const auto [p, d, q, bp, bd, bq] = model.orders;
    for (int order : model.orders)
        if (order < 0 || order > 16) throw std::invalid_argument("Invalid SARIMA order.");
    const auto [begin, end] = model.estimation.value_or(
        std::array<int, 2>{0, static_cast<int>(response.size())});
    if (begin < 0 || begin >= end || end > static_cast<int>(response.size()))
        throw std::invalid_argument("Invalid locked estimation span.");
    if (d > 2 || bd > 2 || end - begin <= d + frequency * bd)
        throw std::invalid_argument("Invalid differencing order for the refresh domain.");
    const auto& fixed = model.fixed_coefficients;
    const int ncoef = p + q + bp + bq;
    if (!fixed.empty() && fixed.size() != static_cast<std::size_t>(ncoef))
        throw std::invalid_argument("Invalid number of fixed SARIMA coefficients.");
    const int nfixed = static_cast<int>(std::count_if(fixed.begin(), fixed.end(),
        [](const auto& value) { return value.has_value(); }));
    const auto filter = detail::pinned_differencing_polynomial(frequency, d, bd);
    // Restrict levels and dated columns before differencing. The full
    // preadjustment data are still needed for forecasting and X-11.
    auto y = model.estimation
        ? detail::pinned_backfilter_apply(filter, {response.begin() + begin, response.begin() + end})
        : detail::pinned_backfilter_apply(filter, response);
    const int k = static_cast<int>(pre.variables.size()) + model.mean;
    if (static_cast<int>(y.size()) - k - (ncoef - nfixed) <= 1)
        throw std::invalid_argument("Insufficient degrees of freedom for the locked model.");
    std::vector<Vector> design;
    // A mean on the differenced series is a column of ones. It is not
    // subtracted from the published levels as a deterministic effect.
    if (model.mean) design.emplace_back(y.size(), 1.);
    for (const auto& variable : pre.variables) {
        const auto start = variable.columns.front().begin() + model.backcast;
        design.push_back(detail::pinned_backfilter_apply(filter, {start + begin, start + end}));
    }

    RefreshResult result;
    if (ncoef) {
        SarimaEstimationRequest request{};
        request.period = frequency;
        request.spec_d = d;
        request.spec_bd = bd;
        request.series.values = y;
        request.series.missing.resize(y.size());
        request.design.columns = k;
        request.design.fixed.resize(k);
        request.design.coefficients.resize(k);
        for (const auto& column : design)
            request.design.values.insert(request.design.values.end(), column.begin(), column.end());
        const std::array<int, 4> sizes{p, q, bp, bq};
        std::size_t offset = 0;
        for (std::size_t j = 0; j < sizes.size(); ++j) {
            auto& block = request.blocks[j];
            block.initial.resize(sizes[j]);
            block.fixed.resize(sizes[j]);
            for (int i = 0; i < sizes[j]; ++i, ++offset) {
                if (fixed.empty() || !fixed[offset]) continue;
                const double value = *fixed[offset];
                if (!std::isfinite(value)) throw std::invalid_argument("Invalid fixed SARIMA coefficient.");
                // X-13 uses all-plus AR signs, unlike the estimator's physical parameters.
                block.initial[i] = (j == 0 || j == 2) ? -value : value;
                block.fixed[i] = 1;
            }
        }
        request.control = {1e-7, 1e-4, true, false, true, true,
            nfixed ? EstimationStartingPoint::Default : EstimationStartingPoint::Multiple,
            EstimationSolver::PinnedLevenbergMarquardt};
        auto fit = estimate_sarima_fixed(request, [] {
            py::gil_scoped_acquire acquire;
            if (PyErr_CheckSignals() != 0) throw py::error_already_set();
        });
        // With no free parameters the core evaluates the likelihood without optimizing.
        const bool likelihood_only = nfixed == ncoef && fit.status == "likelihood_only";
        if ((!fit.converged && !likelihood_only) || !std::isfinite(fit.log_likelihood))
            throw std::runtime_error("RegARIMA estimation failed: " + fit.status);
        result.blocks = std::move(fit.coefficients);
        // The forecasting and likelihood kernels use the all-plus AR polynomial.
        for (int index : {0, 2}) for (double& value : result.blocks[index]) value = -value;
    }
    Vector parameters;
    for (int j : {0, 2, 1, 3})
        parameters.insert(parameters.end(), result.blocks[j].begin(), result.blocks[j].end());
    detail::PinnedRegressionDiagnostics diagnostics;
    auto point = detail::pinned_deviances_evaluate_multi(y, p, bp, q, bq, frequency, design, parameters,
        detail::PinnedComputerShape::Fixed, &diagnostics);
    if (!point || static_cast<int>(point->b.size()) != k || point->rank != k ||
        !std::isfinite(point->log_likelihood))
        throw std::runtime_error("Locked regressors are not jointly estimable.");
    result.regression = std::move(point->b);
    return result;
}

RefreshResult refresh(Vector y, int frequency, int year, int period, const LockedModel& model) {
    const int nb = model.backcast, nf = model.forecast;
    if ((frequency != 4 && frequency != 12) || period < 1 || period > frequency ||
        year < 1 || year > 9999 || y.empty() || nb < 0 || nf < 0 ||
        y.size() + nb + nf > std::numeric_limits<int>::max() || model.positions.size() != model.types.size() ||
        model.seasonal.size() != static_cast<std::size_t>(frequency) ||
        (!model.options.sigma_groups.empty() && model.options.sigma_groups.size() != model.seasonal.size()))
        throw std::invalid_argument("Invalid locked X-13 domain or model.");
    const int n = static_cast<int>(y.size());
    const auto start = static_cast<long long>(period) - 1 - nb;
    const int first = static_cast<int>((start % frequency + frequency) % frequency);
    const calendar_domain domain{year + static_cast<int>((start - first) / frequency), first * (12 / frequency) + 1,
                                 frequency, n + nb + nf};
    X13PreadjustInput pre;
    pre.input = y;
    pre.backcast = nb;
    pre.forecast = nf;
    pre.log = model.log;
    auto add = [&](X13VariableClass cls, X13Component effect, Vector values) {
        if (values.size() != static_cast<std::size_t>(domain.length))
            throw std::invalid_argument("Incomplete locked regression column.");
        pre.variables.push_back({cls, effect, {}, {std::move(values)}});
    };
    if (model.clustering < -1 || model.clustering > static_cast<int>(day_clustering::td7))
        throw std::invalid_argument("Invalid TD clustering.");
    if (model.clustering >= 0)
        for (auto& td : trading_days_contrast(static_cast<day_clustering>(model.clustering), domain))
            add(X13VariableClass::days_related, X13Component::calendar_effect, std::move(td));
    if (model.leap_column)
        add(X13VariableClass::days_related, X13Component::calendar_effect,
            length_of_period_column(calendar_lop::leap_year, domain));
    if (model.easter)
        add(X13VariableClass::moving_holiday, X13Component::calendar_effect,
            easter_column(model.easter, easter_correction::pre_computed, -1, domain));
    if (model.leap_adjust) {
        pre.leap_forward = x13_rsa2c_leap_factors(domain, false);
        pre.leap_reverse = x13_rsa2c_leap_factors(domain, true);
        for (int i = 0; i < n; ++i) y[i] *= pre.leap_forward[nb + i];
    }
    const double rate = transitory_change_rate(frequency, model.tcrate);
    for (std::size_t i = 0; i < model.positions.size(); ++i) {
        if (model.positions[i] < 0 || model.positions[i] >= n || model.types[i] < 0 || model.types[i] > 3)
            throw std::invalid_argument("Invalid locked outlier type or position.");
        const auto type = static_cast<OutlierType>(model.types[i]);
        Vector column(domain.length);
        fill_outlier_column(type, nb + model.positions[i], frequency, rate, column);
        const auto effect = type == OutlierType::LevelShift ? X13Component::trend :
            type == OutlierType::SeasonalOutlier ? X13Component::seasonal : X13Component::irregular;
        add(X13VariableClass::outlier, effect, std::move(column));
    }
    for (double& value : y) {
        if (!std::isfinite(value) || (pre.log && value <= 0))
            throw std::invalid_argument("Invalid observations for the locked transformation.");
        if (pre.log) value = std::log(value);
    }
    auto result = estimate(y, pre, model, frequency);
    for (std::size_t j = 0; j < pre.variables.size(); ++j)
        pre.variables[j].coefficient = {result.regression[j + model.mean]};
    const auto [p, d, q, bp, bd, bq] = model.orders;
    const auto& b = result.blocks;
    pre.arima = ArimaForecastModel{frequency, p, d, q, bp, bd, bq, b[0], b[2], b[1], b[3], model.mean};
    X13RestoreInput restore;
    restore.pre = x13_preadjust(pre);
    if (restore.pre.status != "available") throw std::runtime_error(restore.pre.status);
    restore.mode = model.mode;
    restore.backcast = nb;
    restore.forecast = nf;
    MaskedSeries series;
    series.values = restore.pre.out;
    series.missing.resize(series.values.size());
    auto selection = x11_selection_pass(series, frequency, first + 1, model.seasonal, model.trend,
        model.sigma, model.msr, model.lower, model.upper, nb, nf, model.mode, {}, model.options);
    if (selection.status != "available") throw std::runtime_error(selection.status);
    restore.c17 = std::move(selection.c.c17.values);
    if (model.mode == X11DecompositionMode::log_additive) {
        detail::x13_log_additive_results(selection, model.options, frequency, first + 1, restore.pre.out,
                                        restore.d10, restore.d11, restore.d12, restore.d13);
    } else {
        restore.d10 = std::move(selection.d.d10.values);
        restore.d11 = std::move(selection.d.d11.values);
        restore.d12 = std::move(selection.d.d12.values);
        restore.d13 = std::move(selection.d.d13.values);
    }
    auto finals = x13_restore(restore);
    if (finals.status != "available") throw std::runtime_error(finals.status);
    result.adjusted = std::move(finals.d11final);
    return result;
}
}  // namespace

void bind_refresh(py::module_& module) {
    using namespace pybind11::literals;
    module.def("_x13_refresh", [](Vector series, int frequency, int year, int period, const py::dict& structure) {
        const auto model = read_model(structure);
        RefreshResult result;
        {
            py::gil_scoped_release release;
            result = refresh(std::move(series), frequency, year, period, model);
        }
        const auto& blocks = result.blocks;
        auto arima = py::dict("ar"_a=blocks[0], "ma"_a=blocks[1], "sar"_a=blocks[2], "sma"_a=blocks[3]);
        return py::dict("adjusted"_a=result.adjusted, "arima"_a=arima, "regression"_a=result.regression);
    });
}
