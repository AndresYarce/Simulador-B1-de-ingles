"""
Graph Orchestration - Orquestación del workflow LangGraph.
Ahora con SQLite Checkpointer para memoria conversacional local.
"""
from langgraph.graph import StateGraph, END
from app.application.workflows.state import ConversationState
from app.application.workflows.nodes import routing, retrieval, qualification, response, extractor
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.infrastructure.cache.noop_checkpointer import NoOpCheckpointer
from app.utils.logger import log


def create_conversation_graph(llm_service: LLMServiceInterface) -> StateGraph:
    """
    Crea el grafo de conversación con checkpointer.
    
    Flujo:
    1. Router → Clasifica intención
    2. Extractor → Extrae info del lead
    3. Retrieval → Busca en RAG
    4. Qualification → Valida información
    5. Response → Genera respuesta
    """
    log.info("🔄 Creando grafo de conversación con SQLite Checkpointer...")
    
    # Crear grafo
    graph = StateGraph(ConversationState)
    
    # Wrapper functions para nodos async
    async def route_node(state):
        return await routing.route_message(state, llm_service)
    
    async def extract_node(state):
        return await extractor.extract_lead_info(state, llm_service)
    
    async def respond_node(state):
        return await response.generate_response(state, llm_service)
    
    # Agregar nodos
    graph.add_node("route", route_node)
    graph.add_node("extract", extract_node)
    graph.add_node("retrieve", retrieval.retrieve_context)
    graph.add_node("qualify", qualification.qualify_lead)
    graph.add_node("respond", respond_node)
    
    # Definir flujo - CRÍTICO: qualify ANTES de retrieve
    graph.set_entry_point("route")
    
    graph.add_edge("route", "extract")
    graph.add_edge("extract", "qualify")    # Validar ciudad primero
    graph.add_edge("qualify", "retrieve")   # RAG solo si ciudad confirmada
    graph.add_edge("retrieve", "respond")
    graph.add_edge("respond", END)
    
    # Compilar CON No-Op checkpointer (memoria real viene de la DB)
    checkpointer = NoOpCheckpointer()
    compiled_graph = graph.compile(checkpointer=checkpointer)
    
    log.success("✅ Grafo compilado con No-Op Checkpointer (memoria desde DB)")
    
    return compiled_graph


async def run_conversation_workflow(
    initial_state: ConversationState,
    llm_service: LLMServiceInterface,
    thread_id: str = None
) -> ConversationState:
    """
    Ejecuta el workflow completo con memoria persistente.
    
    Args:
        initial_state: Estado inicial
        llm_service: Servicio LLM
        thread_id: ID del thread (conversation_id) para memoria
    
    Returns:
        Estado final
    """
    log.info("▶️  Ejecutando workflow de conversación...")
    
    graph = create_conversation_graph(llm_service)
    
    # Config con thread_id para checkpointer
    config = {
        "configurable": {
            "thread_id": thread_id or initial_state.get("conversation_id", "default")
        }
    }
    
    # Ejecutar con checkpointer
    final_state = await graph.ainvoke(initial_state, config=config)
    
    log.success(f"✅ Workflow completado - Costo: ${final_state.get('cost_usd', 0):.6f}")
    
    return final_state
