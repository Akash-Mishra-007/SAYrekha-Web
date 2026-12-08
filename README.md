
# SAYrekha — Numerical Optimization Web Application

<p align="center">
  <strong>An Interactive Web Interface for Numerical Optimization</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/SAYrekha/">
    <img src="https://img.shields.io/pypi/v/SAYrekha?color=blue&label=PyPI%20Package" alt="PyPI Version">
  </a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/Framework-Streamlit-FF4B4B" alt="Streamlit">
  <img src="https://img.shields.io/badge/Status-Active-success" alt="Project Status">
</p>

---

## Overview

**SAYrekha** is an interactive web application developed to make numerical optimization more accessible through a user-friendly interface.

The application provides a visual environment for exploring numerical optimization techniques, solving optimization problems, examining iterative computations, and understanding the behaviour of numerical algorithms.

It is built using **Streamlit** and integrates the [SAYrekha Python package](https://pypi.org/project/SAYrekha/), which provides the underlying numerical optimization methods.

The project aims to bridge the gap between mathematical theory and computational implementation by presenting optimization results through interactive tables, numerical outputs, and visualizations.

## Features

- **Interactive Optimization:** Solve numerical optimization problems through a web interface.
- **Multiple Optimization Methods:** Access the optimization methods implemented in the SAYrekha Python package.
- **Iteration Tables:** Examine the iterative calculations and convergence behaviour.
- **Interactive Visualizations:** Explore objective functions and optimization results through Plotly visualizations.
- **Error Analysis:** Visualize numerical error and convergence behaviour where supported by the selected method.
- **Persistent Visitor Counter:** Track application visits using Supabase.
- **Suggestion System:** Submit feedback and suggestions through the integrated Formspree workflow.
- **Dark Interface:** A customized dark theme designed for a consistent user experience.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive web application framework |
| SAYrekha | Numerical optimization engine |
| NumPy | Numerical computations |
| SymPy | Symbolic mathematical expressions |
| Pandas | Tabular data and iteration results |
| Plotly | Interactive visualizations |
| Supabase | Persistent visitor counter |
| Formspree | Suggestion and feedback submissions |

## SAYrekha Python Package

The web application uses the separately published **SAYrekha** Python package as its numerical optimization engine.

**PyPI:** https://pypi.org/project/SAYrekha/

Install the package independently using:

```bash
pip install SAYrekha
```

Example:

```python
import SAYrekha as say

# Initialize the Golden Search Method
solver = say.Golden_Search_Method()

# Solve a numerical optimization problem
solver.solve(
    "x*sin(x)",
    I=[2, 6],
    iter_max=1000,
    tol=1e-6
)

# Display iteration results
print(solver.df)

# Display the optimum
print(solver.least)
print(solver.min_val)

# Generate visualizations
solver.get_plot().show()
solver.get_error_plot().show()
```

For detailed package documentation, installation instructions, and supported optimization methods, visit the [SAYrekha PyPI page](https://pypi.org/project/SAYrekha/).

## Installation and Local Setup

Follow these instructions to run the web application locally.

### 1. Clone the repository

```bash
git clone https://github.com/Akash-Mishra-007/SAYrekha-Web.git
```

### 2. Navigate to the project directory

```bash
cd SAYrekha-Web
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

**macOS / Linux:**

```bash
source .venv/bin/activate
```

**Windows:**

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Configure application secrets

The application uses Streamlit secrets for its Supabase visitor counter.

Create the following file:

```text
.streamlit/secrets.toml
```

Add your own Supabase project credentials:

```toml
[supabase]
url = "YOUR_SUPABASE_PROJECT_URL"
anon_key = "YOUR_SUPABASE_PUBLISHABLE_KEY"
```

Do not commit this file to GitHub.

Email notification settings are optional. If required, they can be configured separately:

```toml
[email]
host = "smtp.gmail.com"
port = 465
user = "YOUR_EMAIL_ADDRESS"
password = "YOUR_GMAIL_APP_PASSWORD"
to = "RECIPIENT_EMAIL_ADDRESS"
```

Never publish passwords, private API keys, or database credentials.

### 7. Run the application

```bash
streamlit run Home.py
```

The application will normally be available at:

```text
http://localhost:8501
```

## Project Structure

```text
SAYrekha-Web/
│
├── Home.py
│
├── pages/
│   └── 1_Optimizer.py
│
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml
│
├── Streamlit/
│   └── config.toml
│
├── requirements.txt
├── visitor_counter.sql
├── .gitignore
└── README.md
```

### Important Files

| File | Description |
|---|---|
| `Home.py` | Main application and landing page |
| `Pages/1_Optimizer.py` | Numerical optimization interface |
| `.streamlit/config.toml` | Streamlit theme and application configuration |
| `.streamlit/secrets.toml` | Local application credentials (not committed) |
| `requirements.txt` | Python dependencies |
| `visitor_counter.sql` | SQL setup for the Supabase visitor counter |
| `.gitignore` | Files and directories excluded from Git |

## Supabase Visitor Counter Setup

The application uses Supabase to maintain a persistent visitor counter.

To configure it:

1. Create a Supabase project.
2. Open the Supabase SQL Editor.
3. Execute the SQL statements in `visitor_counter.sql`.
4. Configure the project URL and publishable key in Streamlit secrets.

The visitor counter uses a database function to increment the visit count while restricting direct table access.

## Deployment

The application can be deployed using **Streamlit Community Cloud**.

### Deployment Steps

1. Push the project to a GitHub repository.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/).
3. Sign in using your GitHub account.
4. Select **Create app**.
5. Choose the `SAYrekha-Web` repository.
6. Select the `main` branch.
7. Set the main file path to:

   ```text
   Home.py
   ```

8. Configure the required Supabase credentials under **App Settings → Secrets**.
9. Deploy the application.

Streamlit Cloud installs the dependencies listed in `requirements.txt`.

## Related Project

**SAYrekha — Python Numerical Optimization Package**

The web application is the interactive frontend for the separately distributed Python package.

- **PyPI:** https://pypi.org/project/SAYrekha/
- **GitHub Repository:** https://github.com/Akash-Mishra-007/SAYrekha-Web

## Author

**Akash Sunil Mishra**

Institute of Chemical Technology, Mumbai

- **GitHub:** [Akash-Mishra-007](https://github.com/Akash-Mishra-007)
- **LinkedIn:** [LinkedIn Profile](https://www.linkedin.com/)

## Acknowledgements

This project brings together numerical optimization, scientific computing, and interactive web development to create an accessible environment for exploring mathematical optimization techniques.

Special acknowledgement to the open-source Python ecosystem and the developers of Streamlit, NumPy, SymPy, Pandas, Plotly, and Supabase.

---

<p align="center">
  <strong>SAYrekha — Making Numerical Optimization Interactive.</strong>
</p>
