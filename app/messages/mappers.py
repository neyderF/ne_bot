
from app.messages.models import MessageModel
from app.messages.schemas import MessageMetadata, MessagePage, MessageResponse

def to_response(message: MessageModel) -> MessageResponse:
    """
    Converts a MessageModel instance to a MessageResponse instance, for a HTTP response.
    """
    return MessageResponse(
        message_id=message.message_id,
        session_id=message.session_id,
        content=message.content,
        timestamp=message.timestamp,
        sender=message.sender,
        metadata=MessageMetadata(
            word_count=message.word_count,
            character_count=message.character_count,
            processed_at=message.processed_at,
        ),
    )


def to_page(messages: list[MessageModel], total: int, limit: int, offset: int) -> MessagePage:
    """
    Builds a MessagePage from a slice of messages plus the total count matching the filters.
    """
    return MessagePage(
        items=[to_response(message) for message in messages],
        total=total,
        limit=limit,
        offset=offset,
    )
