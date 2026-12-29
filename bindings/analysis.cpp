#include "records.hpp"
#include <kalos/arma_optimizer.hpp>
#include <kalos/information.hpp>
#include <kalos/arma_information.hpp>
#include <kalos/detail/ssq_deviances.hpp>
#include <kalos/final_information.hpp>
#include <kalos/prediction_arma_information.hpp>
#include <kalos/interpolation_information.hpp>
#include <kalos/forecast_information.hpp>
#include <kalos/arma_residuals.hpp>
#include <kalos/arma_parameters.hpp>
#include <kalos/arma_objective.hpp>
#include <kalos/arma_identification.hpp>
#include <kalos/regression_likelihood.hpp>
#include <kalos/diffuse_state_space.hpp>
#include <kalos/prediction_moments.hpp>
#include <kalos/transforms.hpp>

namespace {
using namespace pykalos_records;
using namespace kalos;
using pykalos_records::record;

const char* label(ArmaCovarianceMode value) {
    switch (value) {
        case ArmaCovarianceMode::Accurate: return "accurate";
        case ArmaCovarianceMode::Legacy: return "legacy";
    }
    throw std::logic_error("invalid ArmaCovarianceMode");
}

py::dict record(const ObjectiveSample& value) {
    py::dict out;
    out["value"] = value.value;
    out["status"] = value.status;
    return out;
}

py::dict record(const OptimizerTrace& value) {
    py::dict out;
    out["iteration"] = value.iteration;
    out["evaluations"] = value.evaluations;
    out["value"] = value.value;
    out["gradient_norm"] = value.gradient_norm;
    out["gradient_error"] = value.gradient_error;
    out["step_norm"] = value.step_norm;
    out["function_change"] = value.function_change;
    out["step_length"] = value.step_length;
    out["gradient_bound"] = value.gradient_bound;
    return out;
}

py::dict record(const OptimizationResult& value) {
    py::dict out;
    out["status"] = value.status;
    out["converged"] = value.converged;
    out["iterations"] = value.iterations;
    out["evaluations"] = value.evaluations;
    out["gradient_evaluations"] = value.gradient_evaluations;
    out["bfgs_resets"] = value.bfgs_resets;
    out["initial_coordinates"] = value.initial_coordinates;
    out["coordinates"] = value.coordinates;
    out["gradient"] = value.gradient;
    out["gradient_error"] = value.gradient_error;
    out["difference_steps"] = value.difference_steps;
    out["difference_schemes"] = value.difference_schemes;
    out["initial"] = record(value.initial);
    out["final"] = record(value.final);
    out["rejected"] = value.rejected;
    out["trace"] = convert_each(value.trace, [](const auto& v) { return record(v); });
    return out;
}

py::dict record(const RegressionLikelihood& value) {
    py::dict out;
    out["coefficients"] = value.coefficients;
    out["fixed"] = value.fixed;
    out["free_columns"] = value.free_columns;
    out["rank"] = value.rank;
    out["residual_df"] = value.residual_df;
    out["status"] = value.status;
    out["covariance_status"] = value.covariance_status;
    out["unscaled_covariance"] = value.unscaled_covariance;
    out["fixed_covariance"] = value.fixed_covariance;
    out["ml_covariance"] = value.ml_covariance;
    out["residual_covariance"] = value.residual_covariance;
    out["finite_rows"] = value.finite_rows;
    out["whitened_response"] = value.whitened_response;
    out["whitened_design"] = value.whitened_design;
    out["whitened_residuals"] = value.whitened_residuals;
    out["whitening_norm_ratio"] = value.whitening_norm_ratio;
    out["numerically_zero_columns"] = value.numerically_zero_columns;
    out["whitening_zero_tolerance"] = value.whitening_zero_tolerance;
    out["fixed_effect"] = value.fixed_effect;
    out["fitted_effect"] = value.fitted_effect;
    out["adjusted_response"] = record(value.adjusted_response);
    out["residual_series"] = record(value.residual_series);
    out["observed_count"] = value.observed_count;
    out["diffuse_count"] = value.diffuse_count;
    out["finite_count"] = value.finite_count;
    out["initial_diffuse_rank"] = value.initial_diffuse_rank;
    out["remaining_diffuse_rank"] = value.remaining_diffuse_rank;
    out["sum_log_finite_variances"] = value.sum_log_finite_variances;
    out["sum_log_diffuse_variances"] = value.sum_log_diffuse_variances;
    out["sum_squared_standardized"] = value.sum_squared_standardized;
    out["fixed_log_likelihood"] = value.fixed_log_likelihood;
    out["profiled_variance"] = value.profiled_variance;
    out["profiled_log_likelihood"] = value.profiled_log_likelihood;
    out["likelihood_status"] = value.likelihood_status;
    out["profile_status"] = value.profile_status;
    out["difference_polynomial"] = value.difference_polynomial;
    return out;
}

py::dict record(const ArmaDecoded& value) {
    py::dict out;
    out["status"] = value.status;
    out["failed_block"] = value.failed_block;
    out["failed_order"] = value.failed_order;
    out["coefficients"] = value.coefficients;
    out["reflections"] = value.reflections;
    return out;
}

py::dict record(const ArmaObjective& value) {
    py::dict out;
    out["status"] = value.status;
    out["message"] = value.message;
    out["parameters"] = record(value.parameters);
    out["value"] = value.value;
    out["adjusted_log_likelihood"] = value.adjusted_log_likelihood;
    out["likelihood"] = convert_optional(value.likelihood, [](const auto& v) { return record(v); });
    return out;
}

py::dict record(const ArmaIdentification& value) {
    py::dict out;
    out["status"] = value.status;
    out["parameter_status"] = value.parameter_status;
    out["free_parameters"] = value.free_parameters;
    out["rank"] = value.rank;
    out["singular_ratio"] = value.singular_ratio;
    out["minimum_reflection_slack"] = value.minimum_reflection_slack;
    out["rank_tolerance"] = value.rank_tolerance;
    out["near_tolerance"] = value.near_tolerance;
    out["singular_values"] = value.singular_values;
    out["column_norms"] = value.column_norms;
    out["numerator_jacobian"] = convert_optional(value.numerator_jacobian, [](const auto& v) { return matrix_rows(v); });
    return out;
}

py::dict record(const ResidualSample& value) {
    py::dict out;
    out["status"] = value.status;
    out["residuals"] = value.residuals;
    out["effective_count"] = value.effective_count;
    return out;
}

py::dict record(const CompleteResiduals& value) {
    py::dict out;
    out["status"] = value.status;
    out["residuals"] = value.residuals;
    out["regression_coefficients"] = value.regression_coefficients;
    out["interpolated"] = value.interpolated;
    out["rows"] = value.rows;
    out["missing_rows"] = value.missing_rows;
    out["finite_count"] = value.finite_count;
    out["log_determinant"] = value.log_determinant;
    out["sum_squares"] = value.sum_squares;
    out["missing_whitened_design"] = value.missing_whitened_design;
    out["prediction_status"] = value.prediction_status;
    out["prediction_message"] = value.prediction_message;
    out["prediction_known_unit"] = value.prediction_known_unit;
    out["prediction_regression_unit"] = value.prediction_regression_unit;
    out["prediction_total_unit"] = value.prediction_total_unit;
    return out;
}

py::dict record(const ObservedInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["derivative_status"] = value.derivative_status;
    out["curvature_status"] = value.curvature_status;
    out["center"] = record(value.center);
    out["evaluations"] = value.evaluations;
    out["refinements"] = value.refinements;
    out["rank"] = value.rank;
    out["stationary"] = value.stationary;
    out["gradient"] = value.gradient;
    out["gradient_error"] = value.gradient_error;
    out["steps"] = value.steps;
    out["normalized_eigenvalues"] = value.normalized_eigenvalues;
    out["hessian"] = convert_optional(value.hessian, [](const auto& v) { return matrix_rows(v); });
    out["hessian_error"] = convert_optional(value.hessian_error, [](const auto& v) { return matrix_rows(v); });
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["normalized_error"] = value.normalized_error;
    out["eigenvalue_ratio"] = value.eigenvalue_ratio;
    out["rejected"] = value.rejected;
    return out;
}

py::dict record(const ResidualInformation& value) {
    py::dict out;
    out["diagnostics"] = record(value.diagnostics);
    out["center"] = record(value.center);
    out["jacobian"] = convert_optional(value.jacobian, [](const auto& v) { return matrix_rows(v); });
    out["jacobian_error"] = convert_optional(value.jacobian_error, [](const auto& v) { return matrix_rows(v); });
    return out;
}

py::dict record(const LegacyCovarianceState& value) {
    py::dict out;
    out["final_coefficients"] = value.final_coefficients;
    out["working_coefficients"] = value.working_coefficients;
    out["difference_steps"] = value.difference_steps;
    out["damping"] = value.damping;
    out["normalized_sum_squares"] = value.normalized_sum_squares;
    out["effective_count"] = value.effective_count;
    return out;
}

py::dict record(const ArmaInformation& value) {
    py::dict out;
    out["information"] = record(value.information);
    out["structural"] = record(value.structural);
    out["coefficients"] = value.coefficients;
    out["estimation_center"] = convert_optional(value.estimation_center, [](const auto& v) { return record(v); });
    out["free_regression"] = value.free_regression;
    out["residual_df"] = value.residual_df;
    out["covariance_multiplier"] = value.covariance_multiplier;
    out["residual_information"] = convert_optional(value.residual_information, [](const auto& v) { return record(v); });
    out["residual_center"] = convert_optional(value.residual_center, [](const auto& v) { return record(v); });
    out["covariance_mode"] = label(value.covariance_mode);
    out["accurate_covariance"] = convert_optional(value.accurate_covariance, [](const auto& v) { return matrix_rows(v); });
    out["legacy_jacobian"] = convert_optional(value.legacy_jacobian, [](const auto& v) { return matrix_rows(v); });
    out["legacy_information"] = convert_optional(value.legacy_information, [](const auto& v) { return matrix_rows(v); });
    out["normalized_legacy_damping"] = value.normalized_legacy_damping;
    out["legacy_state"] = convert_optional(value.legacy_state, [](const auto& v) { return record(v); });
    return out;
}

py::dict record(const ConditionalRegressionInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["free_columns"] = value.free_columns;
    out["coefficients"] = value.coefficients;
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["effective_count"] = value.effective_count;
    out["residual_df"] = value.residual_df;
    out["free_arma"] = value.free_arma;
    out["residual_variance"] = value.residual_variance;
    return out;
}

py::dict record(const VectorSample& value) {
    py::dict out;
    out["status"] = value.status;
    out["values"] = value.values;
    return out;
}

py::dict record(const VectorJacobian& value) {
    py::dict out;
    out["status"] = value.status;
    out["center"] = record(value.center);
    out["evaluations"] = value.evaluations;
    out["refinements"] = value.refinements;
    out["steps"] = value.steps;
    out["jacobian"] = convert_optional(value.jacobian, [](const auto& v) { return matrix_rows(v); });
    out["error"] = convert_optional(value.error, [](const auto& v) { return matrix_rows(v); });
    out["rejected"] = value.rejected;
    return out;
}

py::dict record(const JointRegressionInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["arma"] = record(value.arma);
    out["free_columns"] = value.free_columns;
    out["coefficients"] = value.coefficients;
    out["normalized_eigenvalues"] = value.normalized_eigenvalues;
    out["effective_count"] = value.effective_count;
    out["residual_df"] = value.residual_df;
    out["evaluations"] = value.evaluations;
    out["ml_variance"] = value.ml_variance;
    out["eigenvalue_ratio"] = value.eigenvalue_ratio;
    out["derivatives"] = record(value.derivatives);
    out["conditional_ml_covariance"] = convert_optional(value.conditional_ml_covariance, [](const auto& v) { return matrix_rows(v); });
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["cross_covariance"] = convert_optional(value.cross_covariance, [](const auto& v) { return matrix_rows(v); });
    out["joint_covariance"] = convert_optional(value.joint_covariance, [](const auto& v) { return matrix_rows(v); });
    out["sensitivity"] = convert_optional(value.sensitivity, [](const auto& v) { return matrix_rows(v); });
    out["sensitivity_error"] = convert_optional(value.sensitivity_error, [](const auto& v) { return matrix_rows(v); });
    return out;
}

py::dict record(const ArmaResiduals& value) {
    py::dict out;
    out["status"] = value.status;
    out["complete_message"] = value.complete_message;
    out["center"] = convert_optional(value.center, [](const auto& v) { return record(v); });
    out["rows"] = value.rows;
    out["unit_innovations"] = value.unit_innovations;
    out["standardized_innovations"] = value.standardized_innovations;
    out["scaled_complete_residuals"] = value.scaled_complete_residuals;
    out["complete"] = record(value.complete);
    out["effective_count"] = value.effective_count;
    out["residual_df"] = value.residual_df;
    out["free_regression"] = value.free_regression;
    out["free_arma"] = value.free_arma;
    out["variance"] = value.variance;
    return out;
}

py::dict record(const LegacyArmaResiduals& value) {
    py::dict out;
    out["status"] = value.status;
    out["message"] = value.message;
    out["basis"] = value.basis;
    out["preliminary"] = value.preliminary;
    out["interpolated"] = value.interpolated;
    out["residuals"] = value.residuals;
    out["scaled_residuals"] = value.scaled_residuals;
    out["calendar_rows"] = value.calendar_rows;
    out["compressed"] = value.compressed;
    out["correction_sign"] = value.correction_sign;
    out["sum_squares"] = value.sum_squares;
    return out;
}

py::dict record(const InterpolationInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["message"] = value.message;
    out["fit"] = record(value.fit);
    out["variance"] = value.variance;
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["known_regression_covariance"] = convert_optional(value.known_regression_covariance, [](const auto& v) { return matrix_rows(v); });
    out["regression_covariance"] = convert_optional(value.regression_covariance, [](const auto& v) { return matrix_rows(v); });
    out["standard_errors"] = value.standard_errors;
    return out;
}

py::dict record(const PredictionArmaInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["message"] = value.message;
    out["arma"] = convert_optional(value.arma, [](const auto& v) { return record(v); });
    out["derivatives"] = record(value.derivatives);
    out["evaluations"] = value.evaluations;
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["increment"] = convert_optional(value.increment, [](const auto& v) { return matrix_rows(v); });
    out["sensitivity"] = convert_optional(value.sensitivity, [](const auto& v) { return matrix_rows(v); });
    out["sensitivity_error"] = convert_optional(value.sensitivity_error, [](const auto& v) { return matrix_rows(v); });
    out["standard_errors"] = value.standard_errors;
    return out;
}

py::dict record(const ForecastInformation& value) {
    py::dict out;
    out["status"] = value.status;
    out["point_status"] = value.point_status;
    out["message"] = value.message;
    out["center"] = convert_optional(value.center, [](const auto& v) { return record(v); });
    out["effective_count"] = value.effective_count;
    out["residual_df"] = value.residual_df;
    out["free_regression"] = value.free_regression;
    out["free_arma"] = value.free_arma;
    out["variance"] = value.variance;
    out["rows"] = value.rows;
    out["points"] = value.points;
    out["standard_errors"] = value.standard_errors;
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    out["known_regression_covariance"] = convert_optional(value.known_regression_covariance, [](const auto& v) { return matrix_rows(v); });
    out["regression_covariance"] = convert_optional(value.regression_covariance, [](const auto& v) { return matrix_rows(v); });
    return out;
}

py::dict record(const PredictionMoments& value) {
    py::dict out;
    out["median_status"] = value.median_status;
    out["mean_status"] = value.mean_status;
    out["covariance_status"] = value.covariance_status;
    out["standard_error_status"] = value.standard_error_status;
    out["median_message"] = value.median_message;
    out["mean_message"] = value.mean_message;
    out["covariance_message"] = value.covariance_message;
    out["standard_error_message"] = value.standard_error_message;
    out["medians"] = value.medians;
    out["means"] = value.means;
    out["standard_errors"] = value.standard_errors;
    out["covariance"] = convert_optional(value.covariance, [](const auto& v) { return matrix_rows(v); });
    return out;
}

py::dict record(const DiffuseNumerics& value) {
    py::dict out;
    out["rank_tolerance"] = value.rank_tolerance;
    out["projection_tolerance"] = value.projection_tolerance;
    out["propagation_rank_checks"] = value.propagation_rank_checks;
    out["maximum_projection_residual"] = value.maximum_projection_residual;
    out["exact_history_certification"] = value.exact_history_certification;
    out["exact_history_zero_count"] = value.exact_history_zero_count;
    out["exact_history_pivot_count"] = value.exact_history_pivot_count;
    out["stable_history_propagation"] = value.stable_history_propagation;
    out["history_reconstructions"] = value.history_reconstructions;
    out["history_frame_rebuilds"] = value.history_frame_rebuilds;
    out["maximum_history_normalization_residual"] = value.maximum_history_normalization_residual;
    out["square_root_finite_covariance"] = value.square_root_finite_covariance;
    out["finite_factor_compressions"] = value.finite_factor_compressions;
    out["finite_factor_clipped_eigenvalues"] = value.finite_factor_clipped_eigenvalues;
    out["finite_factor_initialization_residual"] = value.finite_factor_initialization_residual;
    out["post_pivot_route"] = value.post_pivot_route;
    out["post_pivot_certified_steps"] = value.post_pivot_certified_steps;
    out["post_pivot_certificate_residual"] = value.post_pivot_certificate_residual;
    out["post_pivot_rebuilds"] = value.post_pivot_rebuilds;
    out["post_pivot_rebuild_residual"] = value.post_pivot_rebuild_residual;
    return out;
}

py::dict record(const DiffuseLikelihood& value) {
    py::dict out;
    out["predictions"] = value.predictions;
    out["innovations"] = record(value.innovations);
    out["standardized_innovations"] = record(value.standardized_innovations);
    out["finite_variances"] = value.finite_variances;
    out["diffuse_variances"] = value.diffuse_variances;
    out["update_kind"] = value.update_kind;
    out["rank_before"] = value.rank_before;
    out["rank_after"] = value.rank_after;
    out["observed_count"] = value.observed_count;
    out["diffuse_count"] = value.diffuse_count;
    out["finite_count"] = value.finite_count;
    out["initial_diffuse_rank"] = value.initial_diffuse_rank;
    out["remaining_diffuse_rank"] = value.remaining_diffuse_rank;
    out["last_diffuse_index"] = value.last_diffuse_index;
    out["sum_squared_standardized"] = value.sum_squared_standardized;
    out["sum_log_finite_variances"] = value.sum_log_finite_variances;
    out["sum_log_diffuse_variances"] = value.sum_log_diffuse_variances;
    out["fixed_log_likelihood"] = value.fixed_log_likelihood;
    out["profiled_variance"] = value.profiled_variance;
    out["profiled_log_likelihood"] = value.profiled_log_likelihood;
    out["likelihood_status"] = value.likelihood_status;
    out["profile_status"] = value.profile_status;
    out["final_state"] = value.final_state;
    out["initial_finite_covariance"] = matrix_rows(value.initial_finite_covariance);
    out["initial_diffuse_covariance"] = matrix_rows(value.initial_diffuse_covariance);
    out["final_finite_covariance"] = matrix_rows(value.final_finite_covariance);
    out["final_diffuse_covariance"] = matrix_rows(value.final_diffuse_covariance);
    out["numerics"] = record(value.numerics);
    out["observation_gains"] = value.observation_gains;
    return out;
}

} // namespace

namespace {
using Vector = std::vector<double>;
using Blocks = std::array<Vector, 4>;
using Fixed = std::array<std::vector<std::uint8_t>, 4>;

ArmaParameterMap parameter_map(const Blocks& initial, const Fixed& fixed, double margin) {
    std::array<ArmaParameterBlock, 4> blocks;
    for (std::size_t i = 0; i < blocks.size(); ++i) blocks[i] = {initial[i], fixed[i]};
    return ArmaParameterMap(std::move(blocks), margin);
}

RegressionDesign design(const py::dict& description) {
    const auto columns = description["columns"].cast<std::vector<Vector>>();
    RegressionDesign result{};
    result.columns = columns.size();
    for (const auto& column : columns) {
        if (column.size() != columns.front().size()) throw py::value_error("inconsistent regressor lengths");
        result.values.insert(result.values.end(), column.begin(), column.end());
    }
    result.fixed = description["fixed"].cast<std::vector<std::uint8_t>>();
    result.coefficients = description["coefficients"].cast<Vector>();
    return result;
}

struct ModelData {
    MaskedSeries series;
    RegressionDesign observed;
    int period, d, bd;
    double mean, tolerance, jacobian;

    explicit ModelData(const py::dict& spec)
        : series{spec["values"].cast<Vector>(), spec["missing"].cast<std::vector<std::uint8_t>>()},
          observed(design(spec["design"].cast<py::dict>())),
          period(spec["frequency"].cast<int>()), d(spec["d"].cast<int>()), bd(spec["seasonal_d"].cast<int>()),
          mean(spec["mean"].cast<double>()), tolerance(spec["rank_tolerance"].cast<double>()),
          jacobian(spec["log_jacobian"].cast<double>()) {}
};

struct Problem : ModelData {
    ArmaParameterMap parameters;

    explicit Problem(const py::dict& spec)
        : ModelData(spec), parameters(parameter_map(spec["initial"].cast<Blocks>(), spec["fixed"].cast<Fixed>(),
                                                    spec["reflection_margin"].cast<double>())) {}
};

ResidualScale residual_scale(const std::string& scale) {
    if (scale == "ml") return ResidualScale::ML;
    if (scale == "residual_df") return ResidualScale::ResidualDF;
    throw py::value_error("scale must be ml or residual_df");
}

ArmaInformationMode information_mode(const std::string& mode) {
    if (mode == "profile_ml") return ArmaInformationMode::ProfileML;
    if (mode == "conditional_residual_df") return ArmaInformationMode::ConditionalResidualDF;
    if (mode == "tramo_residual") return ArmaInformationMode::TramoResidual;
    throw py::value_error("unknown ARMA information method");
}

template<class Function>
auto compute(Function function) {
    py::gil_scoped_release release;
    return function();
}

OptimizerControl read_OptimizerControl(const py::dict& options) {
    OptimizerControl c;
    for (auto entry : options) {
        const auto key = py::cast<std::string>(entry.first);
        if (key == "max_iterations") c.max_iterations = py::cast<decltype(c.max_iterations)>(entry.second);
        else if (key == "max_evaluations") c.max_evaluations = py::cast<decltype(c.max_evaluations)>(entry.second);
        else if (key == "max_line_search") c.max_line_search = py::cast<decltype(c.max_line_search)>(entry.second);
        else if (key == "difference_refinements") c.difference_refinements = py::cast<decltype(c.difference_refinements)>(entry.second);
        else if (key == "gradient_tolerance") c.gradient_tolerance = py::cast<decltype(c.gradient_tolerance)>(entry.second);
        else if (key == "step_tolerance") c.step_tolerance = py::cast<decltype(c.step_tolerance)>(entry.second);
        else if (key == "function_tolerance") c.function_tolerance = py::cast<decltype(c.function_tolerance)>(entry.second);
        else if (key == "difference_step") c.difference_step = py::cast<decltype(c.difference_step)>(entry.second);
        else if (key == "armijo") c.armijo = py::cast<decltype(c.armijo)>(entry.second);
        else if (key == "max_step") c.max_step = py::cast<decltype(c.max_step)>(entry.second);
        else throw py::value_error("unknown control: " + key);
    }
    c.validate();
    return c;
}

InformationControl read_InformationControl(const py::dict& options) {
    InformationControl c;
    for (auto entry : options) {
        const auto key = py::cast<std::string>(entry.first);
        if (key == "difference_step") c.difference_step = py::cast<decltype(c.difference_step)>(entry.second);
        else if (key == "difference_refinements") c.difference_refinements = py::cast<decltype(c.difference_refinements)>(entry.second);
        else if (key == "max_evaluations") c.max_evaluations = py::cast<decltype(c.max_evaluations)>(entry.second);
        else if (key == "relative_tolerance") c.relative_tolerance = py::cast<decltype(c.relative_tolerance)>(entry.second);
        else if (key == "absolute_tolerance") c.absolute_tolerance = py::cast<decltype(c.absolute_tolerance)>(entry.second);
        else if (key == "gradient_tolerance") c.gradient_tolerance = py::cast<decltype(c.gradient_tolerance)>(entry.second);
        else if (key == "rank_tolerance") c.rank_tolerance = py::cast<decltype(c.rank_tolerance)>(entry.second);
        else if (key == "weak_tolerance") c.weak_tolerance = py::cast<decltype(c.weak_tolerance)>(entry.second);
        else throw py::value_error("unknown control: " + key);
    }
    c.validate();
    return c;
}
} // namespace

void bind_analysis(py::module_& m) {
    py::class_<ArmaParameterMap>(m, "_ArmaParameterMap")
        .def(py::init(&parameter_map))
        .def_property_readonly("initial_coordinates", &ArmaParameterMap::initial_coordinates)
        .def_property_readonly("modes", &ArmaParameterMap::modes)
        .def("decode", [](const ArmaParameterMap& map, const Vector& x) { return record(map.decode(x)); })
        .def("identify", [](const ArmaParameterMap& map, const Vector& x, int frequency,
                            double rank, double near) { return record(arma_identification(map, x, frequency, rank, near)); });
    m.def("_inverse_log", [](const Vector& points) {
        py::gil_scoped_release release;
        MaskedSeries series{points, std::vector<std::uint8_t>(points.size())};
        return inverse_transform(series, Transform::logarithm).values;
    });
    m.def("_prediction_moments", [](const Vector& locations, const std::vector<Vector>& rows, bool log) {
        DenseMatrix cov(locations.size(), locations.size());
        if (rows.size() != cov.rows()) throw py::value_error("covariance must be square and match location");
        for (std::size_t i = 0; i < rows.size(); ++i) {
            if (rows[i].size() != cov.columns()) throw py::value_error("covariance row length mismatch");
            for (std::size_t j = 0; j < rows[i].size(); ++j) cov(i,j) = rows[i][j];
        }
        return record(prediction_moments(locations, cov, log ? Transform::logarithm : Transform::none));
    });
    m.def("_fixed_likelihood", [](const py::dict& spec, const Blocks& blocks, double variance) {
        const ModelData p(spec);
        const auto fit = compute([&] { return sarima_innovations(p.series, blocks[0], blocks[1], blocks[2],
            blocks[3], p.period, p.d, p.bd, p.mean, variance); });
        auto out = record(fit.likelihood);
        out["expanded_ar"] = fit.expanded_ar;
        out["expanded_ma"] = fit.expanded_ma;
        out["difference"] = fit.difference;
        return out;
    });
    m.def("_regression_likelihood", [](const py::dict& spec, const Blocks& blocks, double variance) {
        const ModelData p(spec);
        return record(compute([&] { return sarima_regression_likelihood(p.series, p.observed, blocks[0],
            blocks[1], blocks[2], blocks[3], p.period, p.d, p.bd, p.mean, variance, p.tolerance); }));
    });
    m.def("_arma_objective", [](const py::dict& spec, const Vector& x) {
        const Problem p(spec);
        return record(compute([&] { return evaluate_arma_objective(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian); }));
    });
    m.def("_arma_optimize", [](const py::dict& spec, const Vector& x, const py::dict& opts) {
        const Problem p(spec);
        const auto control = read_OptimizerControl(opts);
        const auto result = compute([&] { return optimize_arma_objective(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, control); });
        const auto first = std::static_pointer_cast<const ArmaOptimizationPoint>(result.initial.detail);
        const auto last = std::static_pointer_cast<const ArmaOptimizationPoint>(result.final.detail);
        if (!first || !last) throw std::logic_error("missing accepted optimization point");
        auto out = record(result);
        out["success"] = result.converged || result.status == "no_free_parameters";
        out["working_coordinates"] = result.coordinates;
        out["initial_coordinates"] = first->coordinates;
        out["coordinates"] = last->coordinates;
        out["initial"] = record(first->objective);
        out["final"] = record(last->objective);
        out["parameter_diagnostics"] = record(arma_identification(p.parameters, last->coordinates, p.period));
        return out;
    });
    m.def("_arma_information", [](const py::dict& spec, const Vector& x, const py::dict& opts, const std::string& method,
                                  const std::string& covariance, const py::object& state) {
        const Problem p(spec);
        const auto control = read_InformationControl(opts);
        const auto mode = information_mode(method);
        if (covariance != "accurate" && covariance != "legacy") throw py::value_error("unknown covariance mode");
        const auto policy = covariance == "legacy" ? ArmaCovarianceMode::Legacy : ArmaCovarianceMode::Accurate;
        std::optional<LegacyCovarianceState> legacy;
        if (!state.is_none()) {
            const auto data = state.cast<py::dict>();
            legacy = LegacyCovarianceState{data["final_coefficients"].cast<Vector>(),
                data["working_coefficients"].cast<Vector>(), data["difference_steps"].cast<Vector>(),
                data["damping"].cast<double>(), data["normalized_sum_squares"].cast<double>(),
                data["effective_count"].cast<std::size_t>()};
        }
        const auto result = compute([&] { return arma_information(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, control, {}, mode, policy, legacy); });
        auto out = record(result);
        out["conditional_regression"] = record(conditional_regression_information(result));
        return out;
    });
    m.def("_fitted_arma_derivatives", [](const Vector& response, const std::array<Vector, 4>& coefficients,
                                         int period, int nobs) {
        if ((period != 4 && period != 12) || nobs <= 0 || static_cast<std::size_t>(nobs) > response.size())
            throw py::value_error("invalid ARMA information dimensions");
        final_information_request request;
        request.nobs = nobs;
        for (const auto& block : coefficients) {
            if (block.size() > 16) throw py::value_error("invalid ARMA order");
            request.point.insert(request.point.end(), block.begin(), block.end());
        }
        if (request.point.empty()) throw py::value_error("missing ARMA parameters");
        auto& orders = request.orders;
        orders = {static_cast<int>(coefficients[0].size()), static_cast<int>(coefficients[1].size()),
                  static_cast<int>(coefficients[2].size()), static_cast<int>(coefficients[3].size())};
        request.deviance = [&](const Vector& x) -> std::optional<double> {
            const auto point = kalos::detail::pinned_deviances_evaluate(
                response, orders.p, orders.bp, orders.q, orders.bq, period, {}, x);
            if (!point) return std::nullopt;
            return point->ssq_e;
        };
        const auto result = compute([&] { return final_information(request); });
        return py::dict("score"_a=result.score, "covariance"_a=result.asymptotic_covariance);
    });
    m.def("_joint_regression_information", [](const py::dict& spec, const Vector& x, const py::dict& opts) {
        const Problem p(spec);
        const auto control = read_InformationControl(opts);
        return record(compute([&] { return joint_regression_information(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, control); }));
    });
    m.def("_arma_residuals", [](const py::dict& spec, const Vector& x, const std::string& scale, bool legacy, bool log) {
        const Problem p(spec);
        const auto policy = residual_scale(scale);
        const auto fit = compute([&] { return arma_residuals(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, policy); });
        auto out = record(fit);
        if (legacy) out["legacy"] = record(compute([&] { return legacy_arma_residuals(p.series, p.observed,
            fit, p.period, p.d, p.bd, p.mean, p.tolerance, log ? Transform::logarithm : Transform::none); }));
        return out;
    });
    m.def("_interpolation_information", [](const py::dict& spec, const Vector& x, const std::string& scale, bool delta, const py::dict& opts) {
        const Problem p(spec);
        const auto policy = residual_scale(scale);
        const auto control = read_InformationControl(opts);
        const auto fit = compute([&] { return interpolation_information(p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, policy); });
        auto out = record(fit);
        if (delta) out["propagated"] = record(compute([&] { return interpolation_arma_information(fit, p.series, p.observed, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, control); }));
        return out;
    });
    m.def("_forecast_information", [](const py::dict& spec, const Vector& x, const std::string& scale, bool delta, const py::dict& opts,
                                    const py::dict& columns, std::size_t backcasts, std::size_t forecasts) {
        const Problem p(spec);
        const auto context = design(columns);
        const auto policy = residual_scale(scale);
        const auto control = read_InformationControl(opts);
        const auto fit = compute([&] { return forecast_information(p.series, context, backcasts, forecasts, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, policy); });
        auto out = record(fit);
        if (delta) out["propagated"] = record(compute([&] { return forecast_arma_information(fit, p.series, context, backcasts, forecasts, p.parameters, x,
            p.period, p.d, p.bd, p.mean, p.tolerance, p.jacobian, control); }));
        return out;
    });
}
