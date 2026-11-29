"""Request dependencies."""

from fastapi import Request

from airally.services.runtime import Services


def get_services(request: Request) -> Services:
    """Why: routes pull the composed services off the app instead of building them."""
    services = request.app.state.services
    assert isinstance(services, Services)
    return services
