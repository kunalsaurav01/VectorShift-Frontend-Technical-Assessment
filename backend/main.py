# backend/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import networkx as nx   # pip install networkx
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="VectorShift Pipeline Parser",
    description="Receives a node/edge graph and returns stats + DAG check.",
)

# Allow the frontend (http://localhost:3000) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class NodeModel(BaseModel):
    id: str = Field(..., description="Unique node identifier")
    type: str = Field(..., description="Node type key (e.g., 'input', 'text')")
    data: Dict[str, Any] = Field(default_factory=dict)

class EdgeModel(BaseModel):
    id: str = Field(..., description="Unique edge identifier")
    source: str = Field(..., description="Source node id")
    target: str = Field(..., description="Target node id")
    sourceHandle: str | None = None
    targetHandle: str | None = None

class PipelinePayload(BaseModel):
    nodes: List[NodeModel]
    edges: List[EdgeModel]

@app.post("/pipelines/parse")
def parse_pipeline(payload: PipelinePayload):
    """Return node/edge counts and DAG status."""
    # Build a directed graph using networkx
    G = nx.DiGraph()

    # Add nodes (ignoring type & data—they are not needed for DAG check)
    for node in payload.nodes:
        G.add_node(node.id)

    # Add edges
    for edge in payload.edges:
        # Guard against missing nodes
        if edge.source not in G or edge.target not in G:
            raise HTTPException(
                status_code=400,
                detail=f"Edge references unknown node(s): {edge.source} → {edge.target}",
            )
        G.add_edge(edge.source, edge.target)

    num_nodes = G.number_of_nodes()
    num_edges = G.number_of_edges()
    is_dag = nx.is_directed_acyclic_graph(G)

    return {
        "num_nodes": num_nodes,
        "num_edges": num_edges,
        "is_dag": is_dag,
    }

# Optional health check
@app.get("/health")
def health():
    return {"status": "ok"}
