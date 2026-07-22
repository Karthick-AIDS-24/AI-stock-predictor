"""
Stock universe definitions for Indian markets.
Symbols use the NSE ticker as `symbol` and the Yahoo Finance ticker
(NSE suffix `.NS`) as `yahoo_symbol` so the live data provider can fetch
real quotes with no manual mapping step.
"""

NIFTY_50 = [
    ("RELIANCE", "Reliance Industries", "Energy"),
    ("TCS", "Tata Consultancy Services", "IT"),
    ("HDFCBANK", "HDFC Bank", "Banking"),
    ("ICICIBANK", "ICICI Bank", "Banking"),
    ("INFY", "Infosys", "IT"),
    ("HINDUNILVR", "Hindustan Unilever", "FMCG"),
    ("ITC", "ITC Limited", "FMCG"),
    ("SBIN", "State Bank of India", "Banking"),
    ("BHARTIARTL", "Bharti Airtel", "Telecom"),
    ("KOTAKBANK", "Kotak Mahindra Bank", "Banking"),
    ("LT", "Larsen & Toubro", "Infrastructure"),
    ("AXISBANK", "Axis Bank", "Banking"),
    ("BAJFINANCE", "Bajaj Finance", "Financial Services"),
    ("ASIANPAINT", "Asian Paints", "Consumer Durables"),
    ("MARUTI", "Maruti Suzuki", "Automobile"),
    ("SUNPHARMA", "Sun Pharmaceutical", "Pharma"),
    ("TITAN", "Titan Company", "Consumer Durables"),
    ("ULTRACEMCO", "UltraTech Cement", "Cement"),
    ("WIPRO", "Wipro", "IT"),
    ("NESTLEIND", "Nestle India", "FMCG"),
    ("ONGC", "Oil & Natural Gas Corp", "Energy"),
    ("NTPC", "NTPC Limited", "Power"),
    ("POWERGRID", "Power Grid Corp", "Power"),
    ("M&M", "Mahindra & Mahindra", "Automobile"),
    ("TMCV", "Tata Motors Limited (Commercial Vehicles)", "Automobile"),
    ("TATASTEEL", "Tata Steel", "Metals"),
    ("JSWSTEEL", "JSW Steel", "Metals"),
    ("ADANIENT", "Adani Enterprises", "Diversified"),
    ("ADANIPORTS", "Adani Ports", "Infrastructure"),
    ("COALINDIA", "Coal India", "Mining"),
    ("HCLTECH", "HCL Technologies", "IT"),
    ("BAJAJFINSV", "Bajaj Finserv", "Financial Services"),
    ("DRREDDY", "Dr Reddy's Labs", "Pharma"),
    ("CIPLA", "Cipla", "Pharma"),
    ("GRASIM", "Grasim Industries", "Cement"),
    ("HINDALCO", "Hindalco Industries", "Metals"),
    ("HEROMOTOCO", "Hero MotoCorp", "Automobile"),
    ("EICHERMOT", "Eicher Motors", "Automobile"),
    ("BRITANNIA", "Britannia Industries", "FMCG"),
    ("DIVISLAB", "Divi's Laboratories", "Pharma"),
    ("APOLLOHOSP", "Apollo Hospitals", "Healthcare"),
    ("BPCL", "Bharat Petroleum", "Energy"),
    ("TECHM", "Tech Mahindra", "IT"),
    ("INDUSINDBK", "IndusInd Bank", "Banking"),
    ("SBILIFE", "SBI Life Insurance", "Insurance"),
    ("HDFCLIFE", "HDFC Life Insurance", "Insurance"),
    ("UPL", "UPL Limited", "Chemicals"),
    ("SHREECEM", "Shree Cement", "Cement"),
    ("BAJAJ-AUTO", "Bajaj Auto", "Automobile"),
    ("BEL", "Bharat Electronics", "Defence"),
    ("TATACONSUM", "Tata Consumer Products", "FMCG"),
]

# NIFTY Next-50 / broader NIFTY 100-150 constituents, extending the universe
# past the top 50 large-caps. A few of these are more recently listed or
# thinner-history names — analyze_stock() already skips any symbol with
# <60 trading days of history rather than failing, so a handful of these
# having shorter track records doesn't break the pipeline.
NIFTY_NEXT_50 = [
    ("DMART", "Avenue Supermarts", "Retail"),
    ("PIDILITIND", "Pidilite Industries", "Chemicals"),
    ("SIEMENS", "Siemens India", "Capital Goods"),
    ("IOC", "Indian Oil Corporation", "Energy"),
    ("GAIL", "GAIL India", "Energy"),
    ("DLF", "DLF Limited", "Real Estate"),
    ("VEDL", "Vedanta Limited", "Metals"),
    ("PNB", "Punjab National Bank", "Banking"),
    ("BANKBARODA", "Bank of Baroda", "Banking"),
    ("CANBK", "Canara Bank", "Banking"),
    ("IDFCFIRSTB", "IDFC First Bank", "Banking"),
    ("AUBANK", "AU Small Finance Bank", "Banking"),
    ("BANDHANBNK", "Bandhan Bank", "Banking"),
    ("PFC", "Power Finance Corporation", "Financial Services"),
    ("RECLTD", "REC Limited", "Financial Services"),
    ("MUTHOOTFIN", "Muthoot Finance", "Financial Services"),
    ("CHOLAFIN", "Cholamandalam Investment", "Financial Services"),
    ("LICI", "Life Insurance Corporation", "Insurance"),
    ("ICICIGI", "ICICI Lombard General Insurance", "Insurance"),
    ("ICICIPRULI", "ICICI Prudential Life Insurance", "Insurance"),
    ("HAVELLS", "Havells India", "Consumer Durables"),
    ("DIXON", "Dixon Technologies", "Consumer Durables"),
    ("VOLTAS", "Voltas Limited", "Consumer Durables"),
    ("GODREJCP", "Godrej Consumer Products", "FMCG"),
    ("DABUR", "Dabur India", "FMCG"),
    ("MARICO", "Marico Limited", "FMCG"),
    ("COLPAL", "Colgate-Palmolive India", "FMCG"),
    ("VBL", "Varun Beverages", "FMCG"),
    ("UNITDSPR", "United Spirits", "FMCG"),
    ("TRENT", "Trent Limited", "Retail"),
    ("NAUKRI", "Info Edge India", "Internet"),
    ("ETERNAL", "Eternal (Zomato)", "Internet"),
    ("PAYTM", "One97 Communications (Paytm)", "Internet"),
    ("NYKAA", "FSN E-Commerce (Nykaa)", "Internet"),
    ("POLICYBZR", "PB Fintech (Policybazaar)", "Internet"),
    ("IRCTC", "Indian Railway Catering & Tourism", "Travel"),
    ("INDIGO", "InterGlobe Aviation (IndiGo)", "Aviation"),
    ("PIIND", "PI Industries", "Chemicals"),
    ("SRF", "SRF Limited", "Chemicals"),
    ("AMBUJACEM", "Ambuja Cements", "Cement"),
    ("ACC", "ACC Limited", "Cement"),
    ("JINDALSTEL", "Jindal Steel & Power", "Metals"),
    ("SAIL", "Steel Authority of India", "Metals"),
    ("NMDC", "NMDC Limited", "Mining"),
    ("NHPC", "NHPC Limited", "Power"),
    ("TATAPOWER", "Tata Power Company", "Power"),
    ("ADANIGREEN", "Adani Green Energy", "Power"),
    ("ADANIPOWER", "Adani Power", "Power"),
    ("ADANIENSOL", "Adani Energy Solutions", "Power"),
    ("TVSMOTOR", "TVS Motor Company", "Automobile"),
    ("ASHOKLEY", "Ashok Leyland", "Automobile"),
    ("BOSCHLTD", "Bosch Limited", "Automobile"),
    ("MOTHERSON", "Samvardhana Motherson", "Automobile"),
    ("BALKRISIND", "Balkrishna Industries", "Automobile"),
]

INDICES = {
    "NIFTY50": "^NSEI",
    "SENSEX": "^BSESN",
    "BANKNIFTY": "^NSEBANK",
    "INDIAVIX": "^INDIAVIX",
}


def get_universe():
    return [
        {"symbol": sym, "yahoo_symbol": f"{sym}.NS", "company_name": name, "sector": sector, "exchange": "NSE"}
        for sym, name, sector in NIFTY_50 + NIFTY_NEXT_50
    ]
