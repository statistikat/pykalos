#pragma once

#include <kalos/linear_algebra.hpp>
#include <kalos/numerics.hpp>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace pykalos_records {
namespace py = pybind11;
using namespace pybind11::literals;

// Regression covariance blocks are stored as flat, row-major vectors.
inline py::list square_rows(const std::vector<double>& values, std::size_t n) {
    if (values.size() != n * n) throw std::logic_error("incomplete covariance matrix");
    py::list rows;
    for (std::size_t i = 0; i < n; ++i) {
        const auto first = values.begin() + i * n;
        rows.append(std::vector<double>(first, first + n));
    }
    return rows;
}

inline py::list matrix_rows(const kalos::DenseMatrix& matrix) {
    py::list rows;
    for (std::size_t i = 0; i < matrix.rows(); ++i) {
        std::vector<double> row(matrix.columns());
        for (std::size_t j = 0; j < row.size(); ++j) row[j] = matrix(i, j);
        rows.append(row);
    }
    return rows;
}

inline py::dict record(const kalos::MaskedSeries& series) {
    return py::dict("values"_a=series.values,
                    "missing"_a=std::vector<bool>(series.missing.begin(), series.missing.end()));
}

template<class Range, class Convert>
py::list convert_each(const Range& values, Convert convert) {
    py::list out;
    for (const auto& value : values) out.append(convert(value));
    return out;
}

template<class Nullable, class Convert>
py::object convert_optional(const Nullable& value, Convert convert) {
    if (value) return convert(*value);
    return py::none();
}
}
