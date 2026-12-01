# SKILL.md — Jordan Avery — Master Profile

> This file is the single source of truth for all skills, experience, and knowledge.
> It is used as the base for tailoring CVs and motivation letters to specific job postings.
>
> **SAMPLE DATA:** Jordan Avery is a fictional person. Every name, employer, school, metric and link below is invented.
> Replace this whole file with your own profile by running the `master-profile-builder` skill.

---

## Identity

- **Name:** Jordan Avery
- **Location:** Lyon, France — open to hybrid roles in France and Switzerland
- **Email:** jordan.avery@example.com
- **Phone:** +33 6 00 00 00 00
- **LinkedIn:** linkedin.com/in/jordan-avery-example
- **GitHub:** github.com/jordan-avery-example
- **Total Experience:** ~6 years in Data Engineering (+ 2 years Quality Engineering)
- **Side Activity:** Writes a technical blog on data engineering (~3k monthly readers)

---

## Programming Languages

- **Python**: primary language, advanced level, used daily across all professional roles
  - Object-oriented and functional programming patterns
  - PEP8 compliance, Ruff, code quality enforcement
  - Library development (internal tooling, automation)
  - Unit and integration testing (Pytest)
  - Data transformation, ETL, pipeline development
  - Scripting, automation, and tooling
- **SQL**: advanced level
  - Complex queries, joins, aggregations, subqueries
  - Recursive CTEs (Common Table Expressions)
  - Window functions
  - Query optimization and performance tuning
  - PL/pgSQL (procedural extensions)
- **PySpark**: specialist level (3.3+)
  - Large-scale distributed data processing
  - Spark optimization and anti-pattern elimination
  - Spark-to-Polars migration decisions
  - Trained internal teams on PySpark best practices
- **Scala**: exposure through Spark ecosystem
- **TypeScript**: internal dashboard front-ends
- **VBA**: Excel automation (manufacturing internship)
- **Bash**: deployment and automation scripts

---

## Data Engineering & Big Data

- **ETL / ELT pipeline design and implementation**
  - End-to-end pipeline development from ingestion to serving layer
  - Batch and streaming pipeline architecture
  - Medallion architecture (Bronze / Silver / Gold layers)
  - Data lakehouse design patterns
- **PySpark**: distributed processing at scale (12B+ rows at Fabrikam Rail); Spark optimization and anti-pattern elimination
- **Polars**: single-node high-performance processing; selective migration from Spark to cut compute costs
- **DuckDB**: in-process analytics and local prototyping
- **Pandas**: data analysis and transformation
- **Apache Spark**: large-scale distributed processing on Databricks
- **dbt**: SQL transformation layer, tests, and documentation
- **Apache Airflow**: DAG orchestration for batch pipelines
- **Kafka**: streaming ingestion of sensor and market data
- **Data pipeline monitoring**: non-regression tests, data quality checks, alerting, cloud cost monitoring
- **Data quality frameworks**: Great Expectations, Pytest-based data validation
- **REST API**: designed and consumed REST APIs for front-end and M2M services
- **Data modeling**: dimensional modeling, relational modeling, tree structures (recursive CTEs)
- **Maintenance-history pipeline**: cut runtime from 14 hours to 2 hours through PySpark tuning and Polars adoption

---

## Cloud Platforms

### AWS
- **S3**: data lake storage, ingestion and output layers
- **Lambda**: deployed 20+ Lambda functions behind API Gateway
- **Step Functions**: orchestration workflows for data pipelines
- **RDS (PostgreSQL 15)**: designed and deployed RDS infrastructure
- **Glue**: catalog and lightweight ETL jobs
- **API Gateway**: REST API exposure for web front-end and M2M services

### Azure
- **Azure Databricks**: primary compute platform; medallion architecture
- **Azure Functions**: serverless ingestion connectors
- **Azure DevOps**: CI/CD pipelines, automated workflows
- **Azure Data Lake Storage Gen2**: lakehouse storage layer
- **Unity Catalog**: data governance, permissions, and access control
- **Databricks Asset Bundles**: deployment of jobs and pipelines

### GCP
- **BigQuery**: data warehousing and dashboard integration
- **Looker Studio**: dashboard creation and maintenance

---

## Platforms & Tools

### Databricks
- Full Databricks ecosystem (Spark, SQL, Unity Catalog, Asset Bundles, Workflows)
- Medallion architecture design and implementation
- Monitoring, cost tracking, and quality controls on Databricks pipelines

### Snowflake
- Warehouse modeling, Snowpipe ingestion, role-based access control

### Databases
- **PostgreSQL 15**: advanced (recursive CTEs, performance tuning, API backend)
- **DynamoDB**: AWS NoSQL
- **Redis**: caching layer for API responses

### DevOps & CI/CD
- **GitHub Actions**: CI/CD pipeline automation
- **Azure DevOps**: pipeline automation and workflow management
- **GitLab CI**: pipeline automation (unit, integration, end-to-end tests)
- **Docker**: containerization of data applications and services
- **Terraform**: infrastructure as code for AWS and Azure resources
- **Git**: version control, branching strategies, code review workflows

### Testing Frameworks
- **Pytest**: unit, integration, and data quality testing
- **Great Expectations**: automated data quality validation
- **Non-regression testing**: monitoring suite improving data accuracy by 25%
- **End-to-end testing**: full pipeline validation

### Data Visualization & BI
- **Power BI**: operational and executive dashboards
- **Looker Studio**: team-level KPI dashboards
- **Streamlit**: Python-based internal apps

### Project Management & Collaboration
- **Jira**: contributed to 800+ user stories in Agile teams
- **Agile / Scrum**: Professional Scrum Master I certified
- **8D Methodology**: structured problem-solving for quality issues

---

## Architecture & Design Patterns

- **Medallion architecture** (Bronze / Silver / Gold): designed at Contoso Energy and Fabrikam Rail
- **Microservices architecture**: Lambda + API Gateway + Step Functions
- **Data lakehouse**: combined lake and warehouse patterns on AWS and Azure
- **Recursive tree queries**: PostgreSQL CTEs for hierarchical asset data
- **Distributed vs. single-node processing**: Spark-to-Polars migration decisions
- **Event-driven architecture**: Kafka, Lambda triggers, Step Functions
- **Infrastructure as code**: Terraform modules for data platforms

---

## Domain Knowledge

### Rail / Transportation (Fabrikam Rail)
- Rolling-stock maintenance history and asset hierarchies
- Sensor data from train components
- Predictive maintenance data preparation
- Regulatory reporting on fleet availability

### Energy (Contoso Energy)
- Smart-meter and grid sensor data ingestion
- Collaboration with energy analysts and forecasting teams
- Consolidation of multiple metering data sources

### Industrial / Quality Engineering (Tailspin Robotics, Litware Components)
- Root cause analysis (Pareto, Ishikawa, Cpk)
- 8D problem-solving methodology
- Defect rate and non-compliance cost reduction
- ISO 9001 audit support with zero major findings
- Corrective and preventive action (CAPA) implementation

---

## Leadership & Mentoring

- **Northwind Consulting "Data Expert of the Year" 2023**
- **Practice lead** for data engineering within Northwind Consulting's Lyon office
- Code reviewer, tech lead, and mentor for a team of 6 engineers
- Created training materials on:
  - PySpark best practices and Spark optimization
  - Data testing and pipeline monitoring standards
  - Polars and DuckDB for single-node workloads
- Evaluated technical feasibility of client proposals during pre-sales

---

## Soft Skills & Cross-Functional Abilities

- Worked directly with business teams to scope and deliver data projects
- Partnered with maintenance engineers and energy analysts on data applications
- Stakeholder communication across engineering, quality, and business departments
- Strong written technical documentation
- Agile team collaboration: 800+ Jira user stories contributed

---

## Content Creation & Communication

- Technical blog on data engineering (~3k monthly readers)
- Speaker at two local data meetups (Spark performance, data testing)
- Training material creation for internal academies

---

## Certifications

- **Databricks Certified Data Engineer Associate**: Databricks
- **AWS Certified Data Engineer – Associate**: Amazon Web Services
- **Professional Scrum Master I (PSM I)**: Scrum.org

---

## Education

- **Master's Degree, Computer Science & Data**: Université Example Lyon, 2016–2018
  - Focus: databases, distributed systems, machine learning
- **Bachelor's Degree, Industrial Engineering**: Example Institute of Technology, 2013–2016
  - Focus: production systems, quality management, statistics

---

## Languages

- **French**: Native
- **English**: Full Professional (C1)
- **Spanish**: Intermediate (B1)

---

## Work Experience Timeline

| Period | Role | Company | Location |
|---|---|---|---|
| 01/2025 – Present | Senior Data Engineer | Northwind Consulting (for Contoso Energy) | Lyon, France |
| 03/2022 – 12/2024 | Data Engineer / Tech Lead | Northwind Consulting (for Fabrikam Rail) | Lyon, France |
| 09/2019 – 03/2022 | Data Analyst | Adventure Works Analytics | Grenoble, France |
| 09/2018 – 08/2019 | Quality Engineer | Tailspin Robotics | Grenoble, France |
| 02/2018 – 08/2018 | Quality Engineer Intern | Litware Components | Saint-Étienne, France |

---

## Experience

### Senior Data Engineer — Northwind Consulting (mission: Contoso Energy)
**January 2025 – Present | Lyon, France**

- Designed and maintained scalable ingestion and ETL pipelines on Azure Databricks for smart-meter data (~2B readings/month)
- Built Kafka-based streaming ingestion for grid sensor data with sub-minute latency
- Maintained Databricks Asset Bundles and Terraform modules for the data platform
- Worked with energy analysts and forecasting teams to deliver data products
- Consolidated four metering data sources into a single consistent data model
- Implemented monitoring and quality controls with Great Expectations and alerting
- Tracked Databricks costs and led an optimization effort that cut monthly compute spend by 22%
- Produced technical documentation and ran internal sessions on new Databricks features

---

### Data Engineer / Tech Lead — Northwind Consulting (mission: Fabrikam Rail)
**March 2022 – December 2024 | Lyon, France**

- Acted as code reviewer, tech lead, and mentor in a data engineering team of 6
- Processed and transformed 12B+ rows of maintenance and sensor data with PySpark on Databricks
- Migrated selected Spark jobs to single-node Polars, reducing compute costs
- Cut the maintenance-history pipeline runtime from 14 hours to 2 hours through PySpark tuning and Polars adoption
- Designed a PostgreSQL 15 backend on AWS RDS with recursive CTEs to serve asset-hierarchy queries
- Deployed 20+ AWS Lambda functions behind API Gateway for web front-end and M2M services
- Built a monitoring suite with Pytest and non-regression tests, improving data accuracy by 25%
- Set up CI/CD with GitLab CI and Terraform for all data pipelines
- Contributed to 800+ Jira user stories in an Agile team
- Integrated 150+ data sources for fleet maintenance operations

---

### Data Analyst — Adventure Works Analytics
**September 2019 – March 2022 | Grenoble, France**

- Built Power BI dashboards for operations teams, adopted by 40+ active users
- Automated weekly reporting with Python and SQL, saving ~10 hours per week
- Maintained a Looker Studio dashboard on BigQuery used daily by 12 team members
- Supported data migration from on-premise SQL Server to BigQuery

---

### Quality Engineer — Tailspin Robotics
**September 2018 – August 2019 | Grenoble, France**

- Led root cause analysis with Pareto and Ishikawa diagrams, cutting defect rates by 35%
- Rebuilt the defect tracking process with 8D methodology, reducing customer complaints by 40%
- Built a quality KPI dashboard used in monthly executive reviews
- Supported two ISO 9001 audits with zero major findings

---

### Quality Engineer Intern — Litware Components
**February 2018 – August 2018 | Saint-Étienne, France**

- Analyzed machine capability (Cpk) to identify root causes of quality issues
- Implemented corrective actions that reduced scrap costs by 30%
- Built an Excel/VBA dashboard that cut KPI reporting time from 2 days to 3 hours

---

## Open Source Projects

### spark-lint-example — Static checks for common PySpark anti-patterns
**GitHub:** https://github.com/jordan-avery-example/spark-lint-example | **Stars:** 15 | **Language:** Python

- Flags patterns such as `.collect()` on large DataFrames, `.withColumn()` in loops, and UDFs where built-ins exist
- Configurable through `pyproject.toml`; runs in CI and as a pre-commit hook

### dq-yaml-example — YAML-driven data quality checks
**GitHub:** https://github.com/jordan-avery-example/dq-yaml-example | **Stars:** 6 | **Language:** Python

- Declarative row-count, schema, nullability, and regex checks defined in readable YAML
- `warn` or `fail` strategy per check, with console and file logging

---

## Key Quantified Achievements

- Processed **12 billion rows** and integrated **150+ data sources** for Fabrikam Rail
- Reduced maintenance-history pipeline runtime from **14 hours to 2 hours**
- Cut monthly Databricks compute spend by **22%** at Contoso Energy
- Deployed **20+ AWS Lambda functions** behind API Gateway
- Contributed to **800+ Jira user stories** in Agile teams
- Built monitoring suite improving data accuracy by **25%**
- Power BI dashboards adopted by **40+ active users**
- Automated reporting saving **~10 hours per week**
- Reduced defect rates by **35%** and customer complaints by **40%** at Tailspin Robotics
- Supported **2 ISO 9001 audits** with **zero major findings**
- Reduced scrap costs by **30%** at Litware Components

---

## Technology Stack Summary (Quick Reference)

**Languages:** Python, SQL, PL/pgSQL, PySpark, TypeScript, VBA, Bash

**Big Data:** PySpark 3.3+, Polars, DuckDB, Pandas, Spark, dbt, Airflow, Kafka

**Cloud — AWS:** S3, Lambda, Step Functions, RDS, Glue, API Gateway

**Cloud — Azure:** Databricks, Azure Functions, Azure DevOps, ADLS Gen2, Unity Catalog

**Cloud — GCP:** BigQuery, Looker Studio

**Platforms:** Databricks, Snowflake, Streamlit

**Databases:** PostgreSQL, DynamoDB, Redis

**DevOps:** Docker, Terraform, Git, GitHub Actions, GitLab CI, Azure DevOps

**Testing:** Pytest, Great Expectations, non-regression testing, end-to-end testing

**BI / Visualization:** Power BI, Looker Studio, Streamlit

**Methods:** Medallion Architecture, Agile/Scrum, 8D, Pareto, Cpk

---

## CV Design Guidelines

All design rules, font setup, colour palette, layout patterns, and ReportLab implementation details are defined in the `cv-design` skill (`.claude/skills/cv-design/SKILL.md`). Read that skill before generating any CV PDF.

### Content Rules
- Only include skills and experience from this master profile
- Tailor bullet points to the job description keywords
- Never fabricate metrics or experiences
- Keep the professional summary to 3 lines maximum
