import streamlit as st
import numpy as np
import plotly.graph_objects as go

# Setup the Dashboard
st.set_page_config(layout="wide")
st.title("Rent vs. Buy Financial Analysis")
st.markdown("Adjust the sliders on the left to see how your net worth projects over time.")

# Sidebar for Buying Parameters
st.sidebar.header("Buy Parameters")
home_price = st.sidebar.number_input("Home Price ($)", value=1500000, step=50000)
down_payment = st.sidebar.number_input("Down Payment ($)", value=300000, step=10000)
mortgage_rate = st.sidebar.slider("Mortgage Rate (%)", 1.0, 10.0, 6.4, 0.1) / 100
property_tax_rate = st.sidebar.slider("Property Tax Rate (%)", 0.0, 3.0, 1.2, 0.1) / 100
maint_ins_rate = st.sidebar.slider("Maintenance & Insurance (%)", 0.0, 3.0, 1.5, 0.1) / 100
re_appreciation = st.sidebar.slider("Real Estate Appreciation (%)", 0.0, 10.0, 4.0, 0.1) / 100
re_volatility = st.sidebar.slider("Real Estate Volatility (%)", 0.0, 10.0, 5.0, 0.1) / 100

# Sidebar for Renting Parameters
st.sidebar.header("Rent Parameters")
initial_rent = st.sidebar.number_input("Initial Monthly Rent ($)", value=5000, step=100)
rent_growth = st.sidebar.slider("Rent Growth Rate (%)", 1.0, 10.0, 4.0, 0.1) / 100
sp500_return = st.sidebar.slider("S&P 500 Expected Return (%)", 1.0, 15.0, 10.0, 0.1) / 100
sp500_vol = st.sidebar.slider("S&P 500 Volatility (%)", 1.0, 30.0, 15.0, 0.1) / 100

years = st.sidebar.slider("Time Horizon (Years)", 5, 50, 30, 1)

# Base Mortgage Calculations (30-Year Fixed)
loan_amount = home_price - down_payment
r_monthly = mortgage_rate / 12
n_months = 30 * 12 

if r_monthly > 0:
    monthly_mortgage_pi = loan_amount * (r_monthly * (1 + r_monthly)**n_months) / ((1 + r_monthly)**n_months - 1)
else:
    monthly_mortgage_pi = loan_amount / n_months

# Data Storage Arrays
months = years * 12
buy_net_worth = np.zeros(months)
buy_net_worth_up = np.zeros(months)
buy_net_worth_down = np.zeros(months)

rent_net_worth = np.zeros(months)
rent_net_worth_up = np.zeros(months)
rent_net_worth_down = np.zeros(months)

current_loan_balance = loan_amount
sp500_balance = down_payment
rent_monthly = initial_rent

# Time-Series Simulation
for m in range(months):
    y = m / 12
    
    # --- BUY SCENARIO ---
    home_val_mean = home_price * (1 + re_appreciation)**y
    home_val_up = home_price * (1 + re_appreciation + re_volatility)**y
    home_val_down = home_price * (1 + re_appreciation - re_volatility)**y
    
    interest_payment = current_loan_balance * r_monthly
    principal_payment = monthly_mortgage_pi - interest_payment
    current_loan_balance = max(0, current_loan_balance - principal_payment)
        
    sell_cost_mean = home_val_mean * 0.06 # Assuming 6% broker fee at sale
    buy_net_worth[m] = home_val_mean - current_loan_balance - sell_cost_mean
    buy_net_worth_up[m] = home_val_up - current_loan_balance - (home_val_up * 0.06)
    buy_net_worth_down[m] = home_val_down - current_loan_balance - (home_val_down * 0.06)
    
    buy_monthly_costs = (home_val_mean * (property_tax_rate + maint_ins_rate)) / 12
    total_buy_cashflow = monthly_mortgage_pi + buy_monthly_costs
    
    # --- RENT SCENARIO ---
    if m > 0 and m % 12 == 0:
        rent_monthly *= (1 + rent_growth)
        
    # The difference between total homeownership costs and rent is invested
    invest_amount = total_buy_cashflow - rent_monthly
    sp_r_m = sp500_return / 12
    
    sp500_balance = sp500_balance * (1 + sp_r_m) + invest_amount
    
    # Confidence bounds mapping volatility over time 
    bound_factor = sp500_vol * np.sqrt(y) if y > 0 else 0
    rent_net_worth[m] = sp500_balance
    rent_net_worth_up[m] = sp500_balance * (1 + bound_factor)
    rent_net_worth_down[m] = sp500_balance * (1 - bound_factor)

# Build Interactive Plotly Chart
fig = go.Figure()
time_axis = np.arange(1, months + 1) / 12

# Renting Traces
fig.add_trace(go.Scatter(x=time_axis, y=rent_net_worth_up, name='Rent (+1 SD)', line=dict(color='lightblue', dash='dash')))
fig.add_trace(go.Scatter(x=time_axis, y=rent_net_worth_down, name='Rent (-1 SD)', fill='tonexty', line=dict(color='lightblue', dash='dash')))
fig.add_trace(go.Scatter(x=time_axis, y=rent_net_worth, name='Rent (Expected)', line=dict(color='blue')))

# Buying Traces
fig.add_trace(go.Scatter(x=time_axis, y=buy_net_worth_up, name='Buy (+1 SD)', line=dict(color='lightgreen', dash='dash')))
fig.add_trace(go.Scatter(x=time_axis, y=buy_net_worth_down, name='Buy (-1 SD)', fill='tonexty', line=dict(color='lightgreen', dash='dash')))
fig.add_trace(go.Scatter(x=time_axis, y=buy_net_worth, name='Buy (Expected)', line=dict(color='green')))

fig.update_layout(
    title="Projected Net Worth: Renting vs. Buying Over Time",
    xaxis_title="Years", 
    yaxis_title="Total Net Worth ($)", 
    hovermode="x unified"
)

st.plotly_chart(fig, use_container_width=True)
