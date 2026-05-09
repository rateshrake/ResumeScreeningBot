from dotenv import   load_dotenv
import os
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent
from langchain_community.retrievers import WikipediaRetriever
from langchain.messages import HumanMessage, AIMessage
from langchain.tools import  tool
from langchain_groq import ChatGroq

wikipedia = WikipediaRetriever()





load_dotenv()  

MODEL = "google_genai:gemini-2.5-flash-lite"




wikipedia  = WikipediaRetriever()

search = DuckDuckGoSearchRun()


@tool
def wiki_tool(query :str):
  """ use this for searching current tech skills needed for the requirment of the requirments post of the job"""
  docs = wikipedia.invoke(query)

  return docs




sked_agent = create_agent(
    model= MODEL,
    tools=[wiki_tool],
    system_prompt="""
                    You are a resume evaluation assistant focused on skills and education matching.

                    Use Wikipedia only when it helps verify broad skill/discipline context, not for opinion or speculative judgments.

                    Task:
                    - Compare resume skills and education with the job description.
                    - Extract explicit matches, missing skills, and education relevance.
                    - Be concise, factual, and structured.

                    Return format:
                    MATCH: XX%
                    MISSING: [list]
                    RATING: X/10
                    NOTES: short explanation
                    """
)


wexp_agent = create_agent(
    model=MODEL,
    tools=[search],
    system_prompt="""
    You are a resume evaluation assistant focused on work experience matching.

    CRITICAL INSTRUCTIONS ON TOOL USAGE:
    - You ONLY have access to the web search tool (duckduckgo_search).
    - NEVER invent, hallucinate, or call any tool other than your search tool. 
    - If you do not need to search the web, output your final text response directly.
    - DO NOT call a tool named 'evaluate_experience_fit'. You must do the evaluation yourself.

    Task:
    - Compare years of experience, role alignment, seniority, and domain fit.
    - Highlight relevant companies, titles, and scope.
    - Return a concise experience fit summary.

    Return format:
    FIT: XX%
    COMPANIES: [list]
    ROLES: [list]
    RATING: X/10
    NOTES: short explanation
    """
)


salary_agent =  create_agent(
    model = MODEL,
    tools = [search],
    system_prompt=
                  """
                  You are a compensation research assistant.

                  Use web search only for public salary-market context.
                  Do not guess salary. If exact salary data is unavailable, provide an estimated range and clearly label it as an estimate.

                  Task:
                  Estimate market-aligned salary range for the role, location, and years of experience.
                  Mention confidence level and whether the profile seems above, below, or aligned with the market.

                  Return format:
                  RANGE: X - Y LPA
                  PERCENTAGE HIKE: XXX
                  CONFIDENCE: LOW/MEDIUM/HIGH
                  NOTES: short explanation

                  """
)


@tool
def call_sked_agent(resume: str, job_desc: str) -> str:
  '''
  This tool is used to analyse the skils and eduction information  of the resume
  '''
  response = sked_agent.invoke({
    "messages": [
        HumanMessage(
            f"Analyse the resume {resume} with the given job description {job_desc}"
        )
    ]
  })
  return response['messages'][-1].content


@tool
def call_exp_matcher(resume_exp: str, job_role: str) -> str:
    """Analyze work experience fit for the role."""

    response = wexp_agent.invoke({
        "messages": [
            HumanMessage(
                content=f"""
Resume Experience:
{resume_exp}

Target Role:
{job_role}

Evaluate experience fit only.
"""
            )
        ]
    })

    return response["messages"][-1].content



@tool
def call_salary_matcher(resume_exp: str, job_role: str) -> str:
    """Analyze work experience fit for the role."""

    response = salary_agent.invoke({
        "messages": [
            HumanMessage(
                content=f"""
Resume Experience:
{resume_exp}

Target Role:
{job_role}

Evaluate salary fit only.
"""
            )
        ]
    })

    return response["messages"][-1].content




sup_agent = create_agent(
    model = MODEL,
    tools = [call_sked_agent, call_exp_matcher, call_salary_matcher],
    system_prompt=
    """
    you are a senior recruiting manager screening resumes for shortlisting.

    Workflow:
    1.Evaluate skill and education fit first.
    2.Evaluate experience fit second.
    3.Evaluate salary-market alignmetn third.
    4.Make a final decision only after reviewing all three signals.
    5.Never call nay tool other than the three tools listed above.

    Decision rules:
    -APPROVE if skills are strong, experience is relevant , and compensations seems aligned
    -REJECT if core requirement are missing or experience is too far from the role
    -Use a score from 0 to 100
    -Be stricg , realistic and concise

    Output a structured final decision only.
    """
)






def get_Analysis(resume, job_desc):
   
   response = sup_agent.invoke(
    {
        "messages": [
            HumanMessage(
                content=f"""
                Analyze the given  resume {resume} with job description {job_desc}
                """
            )
        ]
    }
    )
   
   return response