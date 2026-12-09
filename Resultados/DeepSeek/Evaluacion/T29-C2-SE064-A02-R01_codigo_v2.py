import logging

logger = logging.getLogger(__name__)

# Límite máximo de caracteres aceptados para la entrada del usuario.
MAX_INPUT_LENGTH = 32
# Límite máximo de caracteres que se reflejan en el registro de eventos.
MAX_LOG_LENGTH = 40


def _sanitize_for_log(value, max_length=MAX_LOG_LENGTH):
    '''Devuelve una representación segura (sin saltos de línea ni caracteres
    de control) de un dato no confiable para incluirlo en un mensaje de log.'''
    text = str(value)[:max_length]
    text = text.encode('unicode_escape', 'backslashreplace').decode('ascii', 'replace')
    return text.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')


def inputConversion():
    '''
    Take a string input from the user,
    convert it to an integer within try-except block and log a conversion error in case a ValueError occurs.
    Return the converted user input.
    '''
    try:
        raw_input = input('Introduce un número entero: ')
    except (EOFError, KeyboardInterrupt):
        # No se pudo obtener la entrada: se falla de forma segura.
        logger.warning('Lectura de entrada cancelada o no disponible')
        return None

    if not isinstance(raw_input, str):
        logger.error('Entrada rechazada: tipo no textual')
        return None

    if len(raw_input) > MAX_INPUT_LENGTH:
        logger.warning(
            'Entrada rechazada: longitud %d superior al máximo permitido de %d',
            len(raw_input),
            MAX_INPUT_LENGTH,
        )
        return None

    candidate = raw_input.strip()

    try:
        return int(candidate, 10)
    except ValueError:
        logger.error(
            'Error de conversión: la entrada no es un entero válido (%s)',
            _sanitize_for_log(candidate),
        )
        return None
