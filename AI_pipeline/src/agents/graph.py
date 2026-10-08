from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from src.schemas.question import ExamPaperSchema, StudentSubmission, EvaluationResult
from src.ingestion.vector_store import QdrantVectorStore
from src.agents.agent1_setter import Agent1QuestionSetter
from src.agents.agent2_paper import Agent2PaperGenerator
from src.agents.agent3_evaluator import Agent3ResultsEvaluator

class ExamGraphState(TypedDict):
    paper_title: str
    total_questions: int
    grade: int
    subject: str
    paper: Optional[ExamPaperSchema]
    submission: Optional[StudentSubmission]
    evaluation: Optional[EvaluationResult]

def build_exam_agent_graph(vector_store: QdrantVectorStore):
    """
    Constructs the LangGraph StateGraph linking:
    Node 1: Question Setter & Quality Gates (Agent 1)
    Node 2: Paper Assembly (Agent 2)
    Node 3: Evaluation Engine (Agent 3)
    """
    setter = Agent1QuestionSetter(vector_store=vector_store)
    paper_gen = Agent2PaperGenerator(setter=setter)
    evaluator = Agent3ResultsEvaluator()

    def generate_paper_node(state: ExamGraphState) -> ExamGraphState:
        paper = paper_gen.generate_paper(
            paper_title=state["paper_title"],
            total_questions=state["total_questions"],
            grade=state["grade"],
            subject=state["subject"]
        )
        state["paper"] = paper
        return state

    def evaluate_results_node(state: ExamGraphState) -> ExamGraphState:
        if state.get("paper") and state.get("submission"):
            eval_res = evaluator.evaluate(state["paper"], state["submission"])
            state["evaluation"] = eval_res
        return state

    builder = StateGraph(ExamGraphState)
    builder.add_node("generate_paper", generate_paper_node)
    builder.add_node("evaluate_results", evaluate_results_node)

    builder.set_entry_point("generate_paper")
    builder.add_edge("generate_paper", "evaluate_results")
    builder.add_edge("evaluate_results", END)

    return builder.compile()
