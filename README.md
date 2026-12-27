

\# Twiggy Genie – Intelligent Food Discovery \& Ordering Platform



\## 1. Project Overview



Twiggy Genie is an intelligent food discovery and ordering platform that helps users discover restaurants and dishes based on dietary preferences, allergens, budget, and food requirements.



It uses a FastAPI backend, an authenticated Model Context Protocol (MCP) server, and a Streamlit frontend to provide an end-to-end food ordering experience.



\## 2. Live Application



\- \*\*Frontend:\*\* Your deployed Streamlit Community Cloud URL

\- \*\*Backend API:\*\* https://twiggy-genie-hxz4.onrender.com

\- \*\*API Documentation:\*\* https://twiggy-genie-hxz4.onrender.com/docs

\- \*\*MCP Endpoint:\*\* https://twiggy-genie-mcp-vmpu.onrender.com/mcp



\## 3. Key Features



\- User registration and login

\- Restaurant and dish discovery

\- Search and filtering by city, budget, and dietary preferences

\- Vegetarian and food preference filtering

\- Allergen-aware food discovery

\- Restaurant menu browsing

\- Add and remove cart items

\- Multi-restaurant cart management

\- Order preview and confirmation

\- Order placement

\- Order tracking and cancellation

\- Rule-based MCP agent for food-ordering workflows



\## 4. Technology Stack



| Component | Technology |

|---|---|

| Frontend | Streamlit |

| Backend | Python, FastAPI |

| Agent Integration | Model Context Protocol (MCP) |

| Database | SQLite |

| HTTP Communication | HTTPX |

| Data Processing | Pandas |

| Version Control | Git and GitHub |



\## 5. Architecture



The application consists of three main components:



1\. Streamlit frontend – provides the user interface.

2\. FastAPI backend – manages authentication, restaurant data, menus, carts, and orders.

3\. MCP server – exposes food discovery and ordering tools to the agent workflow.



\## 6. MCP Tools



The MCP server provides the following tools:



\- `search\_restaurants`

\- `get\_menu`

\- `add\_to\_cart`

\- `view\_cart`

\- `preview\_order`

\- `place\_order`

\- `track\_order`

\- `cancel\_order`



\## 7. Local Setup



\### Clone the repository



```bash

git clone https://github.com/vaishnavivelakurthi/Twiggy-Genie.git

cd Twiggy-Genie

```



\### Create a virtual environment



```bash

python -m venv .venv

```



\### Activate the environment (Windows)



```powershell

.venv\\Scripts\\Activate.ps1

```



\### Install frontend dependencies



```bash

pip install -r requirements.txt

```



\### Install backend dependencies



```bash

pip install -r backend/requirements.txt

```



\### Run the backend



```bash

cd backend

uvicorn main:app --reload --port 8000

```



\### Run the MCP server



Open another terminal in the project folder:



```powershell

python backend/mcp\_server.py

```



\### Run the frontend



Open another terminal:



```powershell

streamlit run frontend/app.py

```



\## 8. Environment Variables



The application uses environment variables for optional AI integration and service configuration.



Refer to `.env.example` for the variable names.



The rule-based MCP workflow does not require a Groq API key. Gemini integration is optional.



\## 9. Feature Status



| Feature | Status |

|---|---|

| User authentication | Implemented |

| Restaurant discovery | Implemented |

| Dish search | Implemented |

| Menu browsing | Implemented |

| Cart management | Implemented |

| Order preview | Implemented |

| Order placement | Implemented |

| Order tracking | Implemented |

| Order cancellation | Implemented |

| MCP integration | Implemented |

| Live deployment | Implemented |



\## 10. Testing



The main ordering workflow was tested:



1\. Search restaurants and dishes.

2\. Retrieve a restaurant menu.

3\. Add a dish to the cart.

4\. View the cart.

5\. Preview the order.

6\. Place the order.

7\. Track the order.

8\. Cancel the order.



\## 11. AI Usage Log



AI assistance was used during development for:



\- Planning the application architecture.

\- Debugging Python and API integration issues.

\- Implementing MCP tool workflows.

\- Improving food discovery and filtering logic.

\- Testing and troubleshooting deployment.



The current ordering agent uses rule-based tool orchestration. No Groq API key is required.



\## 12. Deployment Notes



The frontend is deployed using Streamlit Community Cloud. The backend and MCP server are deployed using Render.



Free hosting services may sleep after inactivity. The SQLite database on an ephemeral hosting filesystem may reset after service restarts or redeployments.



\## 13. Repository



GitHub: https://github.com/vaishnavivelakurthi/Twiggy-Genie



