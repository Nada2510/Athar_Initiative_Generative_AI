from pydantic import BaseModel, Field

class ResearchTask(BaseModel):
    title: str
    query: str
    information_needed: str

class ResearchPlan(BaseModel):
    objective: str
    tasks: list[ResearchTask] = Field(description="2 to 5 independent tasks")

class Finding(BaseModel):
    claim: str
    source_url: str
    source_title: str

class ResearchFindings(BaseModel):
    task_title: str
    findings: list[Finding]

class Analysis(BaseModel):
    key_points: list[str]
    similarities: list[str]
    differences: list[str]
    trends: list[str]
    gaps_and_conflicts: list[str]

class Section(BaseModel):
    heading: str
    body: str

class Report(BaseModel):
    title: str
    introduction: str
    main_findings: list[Section]
    conclusion: str
