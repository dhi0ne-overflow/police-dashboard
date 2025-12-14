# ============================================================
# BANGLADESH POLICE CRIME DASHBOARD — FINAL VERSION (2025)
# Overview + Time Analytics + Crime Type Trends + Forecasting
# ============================================================

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc

from statsmodels.tsa.arima.model import ARIMA



# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------
df = pd.read_csv("cleaned_police_data.csv", parse_dates=["Date"])

df.rename(columns={"Names of Unit": "Unit"}, inplace=True)
df["Year"] = df["Date"].dt.year
df["Month"] = df["Date"].dt.month
df["Month_Name"] = df["Date"].dt.strftime("%b")
df["Date_Label"] = df["Date"].dt.strftime("%B, %Y")

crime_cols = [
    "Dacoity", "Robbery", "Murder", "Speedy Trial", "Riot",
    "Woman & Child Repression", "Kidnapping", "Police Assault",
    "Burglary", "Theft", "Other Cases",
    "Recovery Cases (Arms Act)", "Recovery Cases (Explosive Act)",
    "Recovery Cases (Narcotics)", "Recovery Cases (Smuggling)",
    "Recovery Cases (Total)", "Total Cases"
]

DEFAULT_UNITS = ["DMP", "CMP", "RMP"]
DEFAULT_CRIMES = ["Murder", "Robbery", "Police Assault"]



# ------------------------------------------------------------
# INIT APP
# ------------------------------------------------------------
app = Dash(__name__, external_stylesheets=[dbc.themes.SLATE])
server = app.server



# ------------------------------------------------------------
# PAGE LAYOUT
# ------------------------------------------------------------
app.layout = dbc.Container([

    html.Br(),
    html.H2("Bangladesh Police Crime Intelligence Dashboard",
            style={"textAlign": "center", "color": "#00E5FF"}),

    html.Hr(),

    # FILTERS ---------------------------------------------
    dbc.Row([
        dbc.Col([
            html.Label("Select Police Units:"),
            dcc.Dropdown(
                options=[{"label": u, "value": u}
                         for u in sorted(df["Unit"].unique())],
                id="unit_filter",
                value=DEFAULT_UNITS,
                multi=True
            )
        ], md=4),

        dbc.Col([
            html.Label("Select Crime Types:"),
            dcc.Dropdown(
                options=[{"label": c, "value": c}
                         for c in crime_cols[:-1]],
                id="crime_filter",
                value=DEFAULT_CRIMES,
                multi=True
            )
        ], md=4),

        dbc.Col([
            html.Label("Year Range:"),
            dcc.RangeSlider(
                min=int(df["Year"].min()),
                max=int(df["Year"].max()),
                value=[int(df["Year"].min()), int(df["Year"].max())],
                marks={int(y): str(int(y)) for y in sorted(df["Year"].unique())},
                id="year_filter"
            )
        ], md=4),
    ]),

    html.Br(),

    # KPI CARDS -------------------------------------------
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Total Crimes", style={"color": "#00E5FF"}),
                html.H2(id="kpi_total", style={"color": "white"})
            ])
        ], color="dark"), md=3),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Peak Crime Year", style={"color": "#FF1744"}),
                html.H2(id="kpi_peak", style={"color": "white"})
            ])
        ], color="dark"), md=3),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("YoY Growth", style={"color": "#FFD600"}),
                html.H2(id="kpi_yoy", style={"color": "white"})
            ])
        ], color="dark"), md=3),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Most Affected Unit", style={"color": "#00E676"}),
                html.H2(id="kpi_unit", style={"color": "white"})
            ])
        ], color="dark"), md=3),
    ]),

    html.Br(),

    # TABS -------------------------------------------------
    dcc.Tabs(id="tabs", value="tab_overview", children=[
        dcc.Tab(label="Overview", value="tab_overview"),
        dcc.Tab(label="Time Analytics Dashboard", value="tab_time"),
        dcc.Tab(label="Crime Type Trends", value="tab_trends"),
        dcc.Tab(label="Forecasting", value="tab_forecast"),
        dcc.Tab(label="Raw Data", value="tab_raw"),
    ]),

    html.Div(id="tab_content")

], fluid=True)



# ------------------------------------------------------------
# KPI CALLBACK
# ------------------------------------------------------------
@app.callback(
    Output("kpi_total", "children"),
    Output("kpi_peak", "children"),
    Output("kpi_yoy", "children"),
    Output("kpi_unit", "children"),
    Input("unit_filter", "value"),
    Input("year_filter", "value")
)
def update_kpis(units, yrs):

    d = df[(df["Unit"].isin(units)) &
           (df["Year"] >= yrs[0]) &
           (df["Year"] <= yrs[1])]

    total = int(d["Total Cases"].sum())

    yearly = d.groupby("Year")["Total Cases"].sum()
    peak_year = yearly.idxmax() if len(yearly) else "N/A"

    yoy = (yearly.pct_change().iloc[-1] * 100
           if len(yearly) > 1 else np.nan)

    most_unit = d.groupby("Unit")["Total Cases"].sum().idxmax()

    return f"{total:,}", peak_year, f"{round(yoy, 2)}%", most_unit



# ------------------------------------------------------------
# TAB CONTENT CALLBACK
# ------------------------------------------------------------
@app.callback(
    Output("tab_content", "children"),
    Input("tabs", "value"),
    Input("unit_filter", "value"),
    Input("crime_filter", "value"),
    Input("year_filter", "value")
)
def render_tab(tab, units, crimes, yrs):

    d = df[(df["Unit"].isin(units)) &
           (df["Year"] >= yrs[0]) &
           (df["Year"] <= yrs[1])]

    # =====================================================
    # 1. OVERVIEW TAB
    # =====================================================
    if tab == "tab_overview":

        # --- Crime Type Distribution (Pie)
        crime_totals = d[crimes].sum().sort_values(ascending=False)
        fig_pie = px.pie(
            names=crime_totals.index,
            values=crime_totals.values,
            title="Crime Type Distribution"
        )
        fig_pie.update_layout(template="plotly_dark")

        # --- Crime Comparison Across Units (Total)
        unit_total = d.groupby("Unit")["Total Cases"].sum().reset_index()
        fig_units = px.bar(
            unit_total, x="Unit", y="Total Cases",
            color="Total Cases",
            title="Crime Comparison Across Police Units (Total Crimes)"
        )
        fig_units.update_layout(template="plotly_dark")
        fig_units.update_xaxes(tickangle=-45)

        return html.Div([
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig_pie), md=6),
                dbc.Col(dcc.Graph(figure=fig_units), md=6),
            ]),
        ])



    # =====================================================
    # 2. TIME ANALYTICS TAB
    # =====================================================
    if tab == "tab_time":

        # --- Monthly Crime Trend (continuous time)
        monthly = d.groupby("Date")["Total Cases"].sum().reset_index()
        fig_month = px.line(
            monthly, x="Date", y="Total Cases",
            title="Monthly Crime Trend (Continuous Time)",
            markers=True
        )
        fig_month.update_layout(template="plotly_dark")

        # --- Year-over-Year Crime Levels
        yearly = d.groupby("Year")["Total Cases"].sum().reset_index()
        fig_yoy = px.bar(
            yearly, x="Year", y="Total Cases",
            title="Year-over-Year Crime Levels",
            color="Total Cases"
        )
        fig_yoy.update_layout(template="plotly_dark")

        # --- Seasonal Pattern (Full Row)
        seasonal = d.groupby("Month")["Total Cases"].mean().reset_index()
        seasonal["Month_Name"] = ["Jan","Feb","Mar","Apr","May","Jun",
                                  "Jul","Aug","Sep","Oct","Nov","Dec"]

        fig_season = px.line(
            seasonal, x="Month_Name", y="Total Cases",
            title="Seasonal Crime Pattern (Average Jan–Dec)",
            markers=True
        )
        fig_season.update_layout(template="plotly_dark")
        fig_season.update_xaxes(type="category")

        return html.Div([
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig_month), md=6),
                dbc.Col(dcc.Graph(figure=fig_yoy), md=6),
            ]),
            html.Br(),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig_season), md=12)   # FULL WIDTH ← UPDATED
            ])
        ])



    # =====================================================
    # 3. CRIME TYPE TRENDS — Continuous X Axis
    # =====================================================
    if tab == "tab_trends":

        melt_df = d.melt(
            id_vars=["Date"],
            value_vars=crimes,
            var_name="Crime Type",
            value_name="Cases"
        )

        fig = px.line(
            melt_df, x="Date", y="Cases",
            color="Crime Type",
            title="Crime Type Trends Over Time (Continuous Time)",
            markers=True
        )
        fig.update_layout(template="plotly_dark")

        return dcc.Graph(figure=fig)



    # =====================================================
    # 4. FORECASTING
    # =====================================================
    if tab == "tab_forecast":

        ts = d.groupby("Date")["Total Cases"].sum()

        if len(ts) < 10:
            return html.H4("Not enough data for forecasting.")

        model = ARIMA(ts, order=(2,1,2))
        fit = model.fit()
        forecast = fit.forecast(6)

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=ts.index, y=ts,
                                 mode="lines", name="Actual"))
        fig.add_trace(go.Scatter(
            x=pd.date_range(ts.index.max(), periods=6, freq="M"),
            y=forecast,
            mode="lines+markers",
            name="Forecast"
        ))
        fig.update_layout(template="plotly_dark",
                          title="Crime Forecast (Next 6 Months)")

        return dcc.Graph(figure=fig)



    # =====================================================
    # 5. RAW DATA
    # =====================================================
    if tab == "tab_raw":
        return dash_table.DataTable(
            data=d.to_dict("records"),
            columns=[{"name": c, "id": c} for c in d.columns],
            page_size=20,
            style_header={"backgroundColor": "#222", "color": "white"},
            style_data={"backgroundColor": "#333", "color": "white"},
            style_table={"overflowX": "auto"},
        )



# ------------------------------------------------------------
# RUN SERVER
# ------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
