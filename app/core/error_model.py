class RulesValidationError(ValueError):
    """Violación de una regla de negocio de mensajes, traducible a un 400 por el handler global."""