from Agents import get_Analysis
from datetime import datetime

resume = """
Sreeram Kalluri | Hyderabad, India
Data Scientist | 5+ years experience
Skills: Python, LangChain, TensorFlow, AWS EC2, MLflow, Docker, Kubernetes
Experience: ZignaAI (Cohere Health) - Senior ML Engineer
Projects: LangGraph multi-agent systems, production ML pipelines
"""

job_desc = """
Senior ML Engineer - Remote (India)
Requirements: 4+ years Python/ML experience, LangChain preferred
Must have: AWS, Docker, MLflow
Location: Hyderabad market rates
"""
from langchain.messages import HumanMessage, AIMessage


response = get_Analysis(resume, job_desc)



for mess in response["messages"]:
    mess.pretty_print()




