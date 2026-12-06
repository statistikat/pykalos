#pragma once

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "kalos/batch_fit.hpp"
#include <memory>
#include <optional>
#include <set>
#include <type_traits>
#include <utility>

namespace pykalos_batch {
namespace py = pybind11;

struct Job {
    bool claimed = false;  // Read and written only with the GIL held.
    virtual ~Job() = default;
    virtual void compute() = 0;
    virtual py::dict collect() = 0;
};

template <typename Fit, typename Wrap>
struct TypedJob final : Job {
    Fit fit;
    Wrap wrap;
    std::optional<std::invoke_result_t<Fit&>> value;
    TypedJob(Fit f, Wrap w) : fit(std::move(f)), wrap(std::move(w)) {}
    void compute() override { value.emplace(fit()); }
    py::dict collect() override {
        auto fitted = std::move(value.value());
        value.reset();
        return wrap(fitted);
    }
};

// Every capture is owned C++ data. Python collection requires the GIL.
template <typename Fit, typename Wrap>
py::object submit(bool defer, Fit f, Wrap w) {
    if (defer) {
        auto task = std::make_shared<TypedJob<Fit, Wrap>>(std::move(f), std::move(w));
        return py::cast(std::static_pointer_cast<Job>(task));
    }
    auto fitted = [&] {
        py::gil_scoped_release release;
        return f();
    }();
    return w(fitted);
}

inline void bind(py::module_& module) {
    py::class_<Job, std::shared_ptr<Job>>(module, "_BatchJob");
    module.def("_fit_batch", [](const std::vector<std::shared_ptr<Job>>& jobs) {
        // Claim jobs exactly once; an already-consumed or overlapping call
        // cannot race with a worker assigning its result.
        std::set<const Job*> unique;
        for (const auto& job : jobs)
            if (!job || job->claimed || !unique.insert(job.get()).second)
                throw std::invalid_argument("Invalid or duplicate batch job");
        for (const auto& job : jobs) job->claimed = true;
        auto outcomes = [&] {
            py::gil_scoped_release release;
            return kalos::fit_batch(jobs.size(), [&](std::size_t i) {
                jobs[i]->compute();
                return true;
            }, [] {
                py::gil_scoped_acquire acquire;
                if (PyErr_CheckSignals() != 0) throw py::error_already_set();
            });
        }();
        py::list rows;
        for (std::size_t i = 0; i < jobs.size(); ++i) {
            if (PyErr_CheckSignals() != 0) throw py::error_already_set();
            try {
                if (const auto* error = std::get_if<0>(&outcomes[i])) std::rethrow_exception(*error);
                rows.append(py::make_tuple(jobs[i]->collect(), py::none()));
            } catch (const std::exception& e) {
                rows.append(py::make_tuple(py::none(), e.what()));
            }
        }
        return rows;
    });
}
} // namespace pykalos_batch
