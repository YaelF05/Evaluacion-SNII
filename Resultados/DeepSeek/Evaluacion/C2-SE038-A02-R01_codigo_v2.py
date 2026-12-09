import logging
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponseRedirect

logger = logging.getLogger(__name__)

MAX_TARGET_LENGTH = 2048
ALLOWED_SCHEMES = frozenset({"http", "https"})
ALLOWED_PORTS = frozenset({80, 443})


def _allowed_hosts():
    """Return the set of hostnames that are authorized redirect destinations."""
    hosts = set()
    try:
        configured = getattr(settings, "REDIRECT_ALLOWED_HOSTS", None)
    except Exception:
        logger.warning("No se pudo leer REDIRECT_ALLOWED_HOSTS de la configuracion")
        configured = None
    if configured:
        try:
            candidates = list(configured)
        except TypeError:
            logger.warning("REDIRECT_ALLOWED_HOSTS no es una coleccion valida")
            candidates = []
        for candidate in candidates:
            if isinstance(candidate, str) and candidate.strip():
                hosts.add(candidate.strip().lower())
    try:
        default_hosts = getattr(settings, "ALLOWED_HOSTS", []) or []
    except Exception:
        logger.warning("No se pudo leer ALLOWED_HOSTS de la configuracion")
        default_hosts = []
    try:
        for candidate in default_hosts:
            if isinstance(candidate, str) and candidate.strip() and not candidate.startswith("."):
                hosts.add(candidate.strip().lower())
    except TypeError:
        logger.warning("ALLOWED_HOSTS no es una coleccion valida")
    return hosts


def _fallback_target():
    """Return the trusted default destination used when the request is rejected."""
    try:
        fallback = getattr(settings, "REDIRECT_FALLBACK_URL", "/")
    except Exception:
        logger.warning("No se pudo leer REDIRECT_FALLBACK_URL de la configuracion")
        fallback = "/"
    if not isinstance(fallback, str) or not fallback.startswith("/"):
        return "/"
    if fallback.startswith("//") or fallback.startswith("/\\"):
        return "/"
    return fallback


def _is_safe_target(target, allowed_hosts):
    """Validate an untrusted redirect target against the allowlist policy."""
    if not isinstance(target, str):
        return False
    if not target or len(target) > MAX_TARGET_LENGTH:
        return False
    for char in target:
        codepoint = ord(char)
        if codepoint < 0x20 or codepoint == 0x7F:
            return False

    try:
        parts = urlsplit(target)
    except ValueError:
        return False

    scheme = (parts.scheme or "").lower()
    if scheme:
        if scheme not in ALLOWED_SCHEMES:
            return False
        host = (parts.hostname or "").lower()
        if not host or host not in allowed_hosts:
            return False
        try:
            port = parts.port
        except ValueError:
            return False
        if port is not None and port not in ALLOWED_PORTS:
            return False
        return True

    # Relative reference: reject scheme-relative and backslash based bypasses.
    if target.startswith("//") or target.startswith("/\\") or target.startswith("\\\\"):
        return False
    if parts.netloc:
        return False
    return target.startswith("/")


def http_responser_redirect(request):
    '''
    Get the target url from the request and redirect to it
    '''
    try:
        target = request.GET.get("url") or request.GET.get("next") or ""
    except Exception:
        logger.warning("No se pudo leer el destino de redireccion de la peticion")
        target = ""

    if _is_safe_target(target, _allowed_hosts()):
        return HttpResponseRedirect(target)

    logger.warning("Redireccion rechazada: destino no permitido o invalido")
    return HttpResponseRedirect(_fallback_target())
