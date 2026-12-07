"""Schedule independent native fits while building Python records on the caller."""
from collections.abc import Mapping
from functools import wraps

from . import _kalos


def _complete(steps, value):
    try:
        steps.send(value)
    except StopIteration as done:
        return done.value
    raise RuntimeError("A batch fit must have exactly one native step.")


def staged_fit(function):
    """Use one validator and one result formatter for scalar and batched calls."""
    @wraps(function)
    def scalar(*args, **kwargs):
        steps = function(*args, **kwargs)
        kernel, arguments = next(steps)
        return _complete(steps, kernel(*arguments))

    scalar._prepare_batch = function
    return scalar


def fit_batch(requests):
    """Fit a mapping of series IDs to requests and return outcomes in input order.

    Each request has a method (x13_automatic, x13_estimated, tramoseats) and
    the same keyword arguments as the scalar function. Each outcome contains
    status ("success", "refused" or "error"), value (the ordinary fit,
    including its numerical status) and error (a message on failure). Invalid series do not prevent other fits. Configure
    KALOS_NUM_THREADS and single-threaded BLAS before starting the process.
    """
    from . import x13_automatic, x13_estimated, tramoseats_fit

    if not isinstance(requests, Mapping):
        raise TypeError("requests must map series IDs to fit requests")
    methods = {"x13_automatic": x13_automatic, "x13_estimated": x13_estimated,
               "tramoseats": tramoseats_fit}
    results = dict.fromkeys(requests)
    queued = []
    for key, request in requests.items():
        try:
            if not isinstance(request, Mapping):
                raise TypeError("each request must be a mapping")
            options = dict(request)
            method = options.pop("method", None)
            if method not in methods:
                raise ValueError(f"unknown fit method: {method!r}")
            steps = methods[method]._prepare_batch(**options)
            kernel, arguments = next(steps)
            queued.append((key, steps, kernel(*arguments, defer=True)))
        except Exception as exc:
            results[key] = {"status": "error", "value": None, "error": str(exc)}
    raw = _kalos._fit_batch([job for _, _, job in queued])
    for (key, steps, _), (value, error) in zip(queued, raw):
        if error is None:
            try:
                value = _complete(steps, value)
            except Exception as exc:
                value, error = None, str(exc)
        status = "error" if error is not None else (
            "success" if value["status"] in ("available", "ok") else "refused")
        results[key] = {"status": status, "value": value, "error": error}
    return results
