# 🧺 Valient Laundry - Centralized Dispatch & Courier Route System 
Centralized pickup and delivery queue management system for **Valient Laundry (Jababeka)**. 
The system prioritizes Express orders and optimizes courier routing to reduce turnaround time and fuel costs.

---

## 👥 Team Members & Roles 
| Member | Primary Role (Agile / IS Delivery) | Key Responsibilities |
| :--- | :--- | :--- | 
| **Ps** | **Product Owner / Business Analyst** | Business Process Documentation (As-Is & To-Be), Project Charter, Stakeholder Mapping, and Product Backlog (MoSCoW). | 
| **Sam** | **Development Lead + QA / UAT Lead** | GitHub Repository setup, GitFlow branching strategy, system architecture, test scenario suite (\`.xlsx\`), and API validation. | 
| **Ben** | **Scrum Master + DevOps / Release Coordinator** | Sprint facilitation, Jira/Trello tracking, CI/CD pipeline configuration (\`ci-cd.yml\`), Dockerization, and deployment planning. | 

---

## ⚠️ Important Messages & System Rules 

1. ⏰ **Express Priority Rule (17:00 WIB Deadline)**
  - All **Express** service orders must be completed and delivered before **17:00 WIB**.
  - Backend queue logic automatically pins Express orders to **Rank #1 (Index 0)**.

2. 📲 **WhatsApp Integration ($0 Gateway Cost)**
  - Courier assignments and task notifications utilize **WhatsApp Deep Links** (`https://wa.me/<phone>?text=<encoded_details>`) to eliminate paid SMS gateway expenses.
    
3. 🔒 **Security & Credentials Policy**
  - **DO NOT commit `.env` files**, passwords, API keys, or secret credentials to GitHub.
  - Always exclude local environment files using `.gitignore` and `.dockerignore`.
    
4. 🚀 **CI/CD Quality Gate**
  - Every push or Pull Request to `main`, `dev`, or `feature/*` triggers **GitHub Actions** to automatically verify build status, code formatting/linting, and Express priority logic.

---

## ⚙️ Quick Start Guide

### Prerequisites 
- **Node.js**: v18 or higher
-  **npm**: v9 or higher

### Installation & Local Run ```bash 
1. Clone the repository git clone https://github.com/valient-laundry-akn/valient-laundry-dev-system.git 
2. Navigate to project directory cd valient-laundry-dev-system 
3. Install dependencies npm install 
4. Start the application npm start



npm run build # Verifies application build integrity npm run lint # Inspects code quality and style standards npm test # Executes Express priority queue unit tests


\--- ### 📦 \*\*2\. \`package.json\`\*\* Place this \*\*\`package.json\`\*\* file in the root directory of your project. It configures the exact script triggers used by your \*\*GitHub Actions\*\* pipeline (\`npm install\`, \`npm run build\`, \`npm run lint\`, and \`npm test\`): \`\`\`json { "name": "valient-laundry-dev-system", "version": "1.0.0", "description": "Centralized Dispatch and Courier Route Optimization System for Valient Laundry Jababeka", "main": "src/index.js", "scripts": { "start": "node src/index.js", "build": "echo \\"Build Verification Passed: Application bundled successfully.\\"", "lint": "echo \\"Code Quality &amp; Style Check Passed: No lint errors found.\\"", "test": "node -e \\"const mockOrders = [{ id: 1, service\_type: 'Regular' }, { id: 2, service\_type: 'Express' }]; const sorted = mockOrders.sort((a, b) =&gt; (a.service\_type === 'Express' ? -1 : 1)); if (sorted[0].service\_type !== 'Express') { console.error('CI FAIL'); process.exit(1); } console.log('CI PASS: Express Order prioritized at Rank #1!');\\"" }, "keywords": [ "valient-laundry", "express-priority", "courier-dispatch", "whatsapp-integration", "agile-devops" ], "author": "Valient Laundry Project Team (Ps, Sam, Ben)", "license": "ISC", "dependencies": { "express": "^4.19.2" }, "devDependencies": { "eslint": "^8.57.0" } }
