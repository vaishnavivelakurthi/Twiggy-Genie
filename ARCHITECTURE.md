

\# Twiggy Genie – System Architecture



\## 1. Architecture Overview



Twiggy Genie follows a modular client-server architecture with three major components:



\- Streamlit frontend

\- FastAPI commerce backend

\- MCP server for agent-tool communication



\## 2. Architecture Diagram



```mermaid

flowchart TD

&#x20;   A\[User] --> B\[Streamlit Frontend]

&#x20;   B --> C\[MCP Client]

&#x20;   C --> D\[Authenticated MCP Server]

&#x20;   D --> E\[Food Discovery and Ordering Tools]

&#x20;   E --> F\[FastAPI Backend]

&#x20;   F --> G\[SQLite Database]



&#x20;   G --> H\[Restaurants]

&#x20;   G --> I\[Dishes]

&#x20;   G --> J\[Users]

&#x20;   G --> K\[Carts and Orders]

```



\## 3. Component Responsibilities



\### Frontend – Streamlit



\- Displays the food discovery interface.

\- Collects user preferences and search criteria.

\- Displays restaurant and dish results.

\- Supports cart and checkout operations.

\- Communicates with backend APIs and MCP tools.



\### Backend – FastAPI



\- Handles user authentication.

\- Provides restaurant and dish search endpoints.

\- Retrieves restaurant menus.

\- Manages cart operations.

\- Processes order previews and placements.

\- Supports order tracking and cancellation.



\### MCP Server



The MCP server exposes backend functionality through structured tools.



Tools include:



\- `search\_restaurants`

\- `get\_menu`

\- `add\_to\_cart`

\- `view\_cart`

\- `preview\_order`

\- `place\_order`

\- `track\_order`

\- `cancel\_order`



The server uses Streamable HTTP transport.



\## 4. Data Model



The SQLite database stores the application's commerce data.



Main entities:



| Entity | Responsibility |

|---|---|

| Users | User accounts and authentication |

| Restaurants | Restaurant information and locations |

| Dishes | Food items, prices, and dietary attributes |

| Cart | Selected food items |

| Orders | Order records and status |

| Order Items | Individual dishes within orders |

| Order Confirmations | Order preview and confirmation data |



\### Entity Relationships



\- A restaurant can have multiple dishes.

\- A user can manage a cart.

\- A cart can contain dishes from multiple restaurants.

\- An order can contain multiple order items.

\- Order items reference the corresponding dishes and restaurants.



\## 5. Food Discovery Workflow



1\. User enters food requirements.

2\. Frontend sends search criteria through the MCP client.

3\. MCP server invokes the appropriate tool.

4\. Tool communicates with the FastAPI backend.

5\. Backend queries the SQLite database.

6\. Matching results are returned to the frontend.



\## 6. Ordering Workflow



1\. User selects a restaurant and dish.

2\. The dish is added to the user's cart.

3\. The cart is retrieved for review.

4\. Order preview generates confirmation information.

5\. User confirms the order.

6\. The backend creates the order.

7\. User can track or cancel the order.



\## 7. Design Decisions and Trade-offs



\### Streamlit



Chosen to build a Python-based interactive frontend quickly without requiring a separate JavaScript frontend.



\### FastAPI



Chosen for its lightweight architecture, API development capabilities, and automatic API documentation.



\### MCP



Chosen to expose application capabilities as structured tools that an AI agent or MCP client can invoke.



\### SQLite



Chosen for simple local development and lightweight relational data storage.



Trade-off: SQLite on free cloud hosting with ephemeral storage does not guarantee persistent data after service restarts or redeployments.



\### Rule-Based Agent



A rule-based workflow is used for predictable tool orchestration without requiring a paid LLM API key.



\## 8. Security Considerations



\- Environment variables are used for optional secrets and configuration.

\- Authentication is used for user-specific operations.

\- MCP tools validate their inputs.

\- Untrusted restaurant descriptions are treated as data rather than executable instructions.

\- Secret files are excluded through `.gitignore`.



\## 9. Deployment Architecture



| Component | Hosting |

|---|---|

| Frontend | Streamlit Community Cloud |

| Backend API | Render |

| MCP Server | Render |

| Source Code | GitHub |



\## 10. Future Improvements



\- Persistent production database.

\- Stronger authentication and authorization.

\- Real-time restaurant availability.

\- Improved recommendation models.

\- Automated integration testing.

\- Production monitoring and logging.

```





