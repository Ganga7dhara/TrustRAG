
from database.db import initialize_database

from conversation_memory.memory import (
    initialize_memory_tables,
    create_conversation,
    save_message,
    get_history,
    get_relevant_memory,
    resolve_contextual_query,
    clear_conversation
)


def main():
    initialize_database()
    initialize_memory_tables()

    conversation_id = create_conversation()

    print("Conversation ID:", conversation_id)

    save_message(
        conversation_id,
        "user",
        "What is hybrid retrieval?"
    )

    save_message(
        conversation_id,
        "assistant",
        "Hybrid retrieval combines keyword and semantic search."
    )

    query = "How does it improve factual accuracy?"

    resolved_query = resolve_contextual_query(
        conversation_id,
        query
    )

    print("\nResolved query:")
    print(resolved_query)

    relevant = get_relevant_memory(
        conversation_id,
        query,
        top_k=3
    )

    print("\nRelevant memory:")
    for item in relevant:
        print(item)

    print("\nHistory before clearing:")
    print(get_history(conversation_id))

    clear_conversation(conversation_id)

    print("\nHistory after clearing:")
    print(get_history(conversation_id))


if __name__ == "__main__":
    main()
