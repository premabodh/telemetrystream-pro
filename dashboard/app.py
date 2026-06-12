import dash
from dash import dcc, html, dash_table, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd
import requests
from datetime import datetime

# Initialize the Dash app with Bootstrap theme
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "TelemetryStream-Pro Dashboard"

# Backend API URL
API_URL = "http://localhost:8000"

# Layout of the dashboard
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("TelemetryStream-Pro Dashboard", className="text-center text-primary mb-4"), width=12)
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Real-Time Stream Grid"),
                dbc.CardBody([
                    dcc.Interval(
                        id='interval-component',
                        interval=5*1000,  # update every 5 seconds
                        n_intervals=0
                    ),
                    html.Div(id='live-update-table')
                ])
            ])
        ], width=12)
    ], className="mb-4"),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Data Visualization Vault"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.Label("Select Device:"),
                            dcc.Dropdown(
                                id='device-dropdown',
                                options=[],  # will be populated via callback
                                placeholder="Select a device"
                            )
                        ], width=6),
                        dbc.Col([
                            html.Label("Select Time Range:"),
                            dcc.Dropdown(
                                id='time-range-dropdown',
                                options=[
                                    {'label': 'Last 1 hour', 'value': 1},
                                    {'label': 'Last 6 hours', 'value': 6},
                                    {'label': 'Last 24 hours', 'value': 24},
                                    {'label': 'Last 7 days', 'value': 168}
                                ],
                                value=24
                            )
                        ], width=6)
                    ]),
                    dcc.Graph(id='metric-chart')
                ])
            ])
        ], width=12)
    ], className="mb-4"),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Control Panel"),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Device Name"),
                                dbc.Input(type="text", id="device-name-input", placeholder="Enter device name")
                            ], width=3),
                            dbc.Col([
                                dbc.Label("Metric Type"),
                                dbc.Input(type="text", id="metric-type-input", placeholder="Enter metric type")
                            ], width=3),
                            dbc.Col([
                                dbc.Label("Reading Value"),
                                dbc.Input(type="number", id="reading-value-input", placeholder="Enter reading value")
                            ], width=3),
                            dbc.Col([
                                dbc.Label("Upper Threshold (Optional)"),
                                dbc.Input(type="number", id="upper-threshold-input", placeholder="Enter upper threshold")
                            ], width=3)
                        ], className="mb-3"),
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Status"),
                                dbc.Select(
                                    id="status-select",
                                    options=[
                                        {"label": "Normal", "value": "normal"},
                                        {"label": "Warning", "value": "warning"},
                                        {"label": "Critical", "value": "critical"}
                                    ],
                                    value="normal"
                                )
                            ], width=3),
                            dbc.Col([
                                dbc.Button("Submit Record", id="submit-button", color="primary", className="me-2"),
                                dbc.Button("Clear Form", id="clear-button", color="secondary")
                            ], width=3, className="d-grid gap-2 d-md-flex justify-content-md-end")
                        ]),
                        html.Div(id='submit-feedback', className="mt-3")
                    ])
                ])
            ])
        ], width=12)
    ])
], fluid=True)

# Callback to update the device dropdown options and the live table
@app.callback(
    [Output('device-dropdown', 'options'),
     Output('live-update-table', 'children')],
    [Input('interval-component', 'n_intervals')]
)
def update_dropdown_and_table(n):
    try:
        # Fetch metrics from the API
        response = requests.get(f"{API_URL}/api/metrics/?limit=100")
        if response.status_code == 200:
            metrics = response.json()
            
            # Populate device dropdown
            devices = list(set([m['device_name'] for m in metrics]))
            device_options = [{'label': device, 'value': device} for device in devices]
            
            # Prepare data for the table
            if metrics:
                df = pd.DataFrame(metrics)
                # Select and rename columns for display
                display_df = df[['id', 'device_name', 'metric_type', 'reading_value', 'status', 'timestamp']].copy()
                display_df['timestamp'] = pd.to_datetime(display_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
                display_df.columns = ['ID', 'Device Name', 'Metric Type', 'Reading Value', 'Status', 'Timestamp']
                
                # Create a Dash DataTable
                table = dash_table.DataTable(
                    data=display_df.to_dict('records'),
                    columns=[{"name": i, "id": i} for i in display_df.columns],
                    page_size=10,
                    style_table={'overflowX': 'auto'},
                    style_cell={
                        'textAlign': 'left',
                        'padding': '10px'
                    },
                    style_header={
                        'backgroundColor': 'rgb(230, 230, 230)',
                        'fontWeight': 'bold'
                    },
                    style_data_conditional=[
                        {
                            'if': {'filter_query': '{Status} = "warning"'},
                            'backgroundColor': '#fff3cd',
                            'color': 'black'
                        },
                        {
                            'if': {'filter_query': '{Status} = "critical"'},
                            'backgroundColor': '#f8d7da',
                            'color': 'black'
                        }
                    ]
                )
            else:
                table = html.Div("No metrics data available", className="text-center text-muted py-3")
                
            return device_options, table
        else:
            return [], html.Div(f"Error fetching data: {response.status_code}", className="text-danger")
    except Exception as e:
        return [], html.Div(f"Error connecting to backend: {str(e)}", className="text-danger")

# Callback to update the chart based on selected device and time range
@app.callback(
    Output('metric-chart', 'figure'),
    [Input('device-dropdown', 'value'),
     Input('time-range-dropdown', 'value')]
)
def update_chart(selected_device, hours):
    if not selected_device:
        # Return an empty chart with a message
        fig = px.line(title="Select a device to view metrics")
        fig.update_layout(xaxis_title="Time", yaxis_title="Reading Value")
        return fig
    
    try:
        # Fetch metrics for the selected device within the time range
        # We'll get more data and then filter by time in Python for simplicity
        response = requests.get(f"{API_URL}/api/metrics/?device_name={selected_device}&limit=1000")
        if response.status_code == 200:
            metrics = response.json()
            
            if not metrics:
                fig = px.line(title=f"No data available for {selected_device}")
                fig.update_layout(xaxis_title="Time", yaxis_title="Reading Value")
                return fig
            
            df = pd.DataFrame(metrics)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by time range (last N hours)
            cutoff_time = datetime.now() - pd.Timedelta(hours=hours)
            df = df[df['timestamp'] >= cutoff_time]
            
            if df.empty:
                fig = px.line(title=f"No data in the last {hours} hours for {selected_device}")
                fig.update_layout(xaxis_title="Time", yaxis_title="Reading Value")
                return fig
            
            # Sort by timestamp
            df = df.sort_values('timestamp')
            
            # Create line chart
            fig = px.line(df, x='timestamp', y='reading_value', 
                          title=f'{selected_device} Metric Over Time (Last {hours} hours)')
            fig.update_layout(
                xaxis_title="Time",
                yaxis_title="Reading Value",
                hovermode="x unified"
            )
            
            # Add upper threshold as a line if available
            if 'upper_threshold' in df.columns and df['upper_threshold'].notna().any():
                # We'll use the average upper threshold for the line (or you could plot per point)
                avg_threshold = df['upper_threshold'].mean()
                if not pd.isna(avg_threshold):
                    fig.add_hline(y=avg_threshold, line_dash="dash", line_color="red",
                                  annotation_text="Avg Upper Threshold", annotation_position="top left")
            
            return fig
        else:
            fig = px.line(title=f"Error fetching data for {selected_device}")
            fig.update_layout(xaxis_title="Time", yaxis_title="Reading Value")
            return fig
    except Exception as e:
        fig = px.line(title=f"Error: {str(e)}")
        fig.update_layout(xaxis_title="Time", yaxis_title="Reading Value")
        return fig

# Callback to handle form submission
@app.callback(
    Output('submit-feedback', 'children'),
    [Input('submit-button', 'n_clicks')],
    [State('device-name-input', 'value'),
     State('metric-type-input', 'value'),
     State('reading-value-input', 'value'),
     State('upper-threshold-input', 'value'),
     State('status-select', 'value')]
)
def submit_metric(n_clicks, device_name, metric_type, reading_value, upper_threshold, status):
    if n_clicks is None:
        return ""
    
    # Basic validation
    if not device_name or not metric_type or reading_value is None:
        return dbc.Alert("Device Name, Metric Type, and Reading Value are required!", color="danger")
    
    try:
        # Prepare the payload
        payload = {
            "device_name": device_name,
            "metric_type": metric_type,
            "reading_value": reading_value,
            "upper_threshold": upper_threshold if upper_threshold else None,
            "status": status
        }
        
        # Send POST request to the API
        response = requests.post(f"{API_URL}/api/metrics/", json=payload)
        
        if response.status_code == 200:
            # Clear the form by returning empty strings for the inputs (we'll do this via clientside callback or just show success)
            success_msg = dbc.Alert("Metric submitted successfully!", color="success")
            # We could also clear the form here, but for simplicity we'll just show the message.
            # In a real app, we might use a clientside callback to reset the form.
            return success_msg
        else:
            error_msg = f"Error: {response.status_code} - {response.text}"
            return dbc.Alert(error_msg, color="danger")
    except Exception as e:
        return dbc.Alert(f"Error submitting metric: {str(e)}", color="danger")

# Callback to clear the form
@app.callback(
    [Output('device-name-input', 'value'),
     Output('metric-type-input', 'value'),
     Output('reading-value-input', 'value'),
     Output('upper-threshold-input', 'value'),
     Output('status-select', 'value')],
    [Input('clear-button', 'n_clicks')]
)
def clear_form(n_clicks):
    if n_clicks is None:
        return ("", "", None, None, "normal")
    return ("", "", None, None, "normal")

# Run the app
if __name__ == '__main__':
    app.run_server(debug=True, host='0.0.0.0', port=8050)
