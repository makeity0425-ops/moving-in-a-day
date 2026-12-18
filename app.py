import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="日中平均値動きアナライザー", layout="wide")
st.title("📈 5分足 日中平均値動きアナライザー（直近60日）")
st.write("指定した銘柄の直近60日間の5分足データを時間帯ごとに平均化し、その日の始値に対して何％動いているかを可視化します。")

# ユーザー入力UI
col1, col2 = st.columns([2, 1])
with col1:
    ticker = st.text_input("ティッカーシンボルを入力（日本株は末尾に .T）", value="8593.T", help="例: 7203.T（トヨタ）, 8593.T（三菱HCキャピタル）, NVDA（エヌビディア）")
with col2:
    st.write("")
    st.write("")
    run_btn = st.button("分析を実行", type="primary")

if run_btn and ticker:
    with st.spinner(f"{ticker} のデータを取得・計算しています..."):
        df = yf.download(ticker, period="60d", interval="5m", progress=False)
        
        if df.empty:
            st.error("データを取得できませんでした。ティッカーシンボルが正しいか確認してください。")
        else:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            if df.index.tz is None:
                df.index = df.index.tz_localize('UTC').tz_convert('Asia/Tokyo')
            else:
                df.index = df.index.tz_convert('Asia/Tokyo')

            df['Date'] = df.index.date
            df['Time'] = df.index.strftime('%H:%M')

            # 各日の始値を取得して変化率を計算
            daily_open = df.groupby('Date')['Open'].first().rename('DayOpen')
            df = df.merge(daily_open, on='Date')
            df['Return_Pct'] = (df['Close'] - df['DayOpen']) / df['DayOpen'] * 100

            intraday_avg = df.groupby('Time')['Return_Pct'].agg(['mean', 'median', 'count']).reset_index()
            max_days = intraday_avg['count'].max()
            intraday_avg = intraday_avg[intraday_avg['count'] >= max_days * 0.5]
            intraday_avg.columns = ['時刻', '平均変化率(%)', '中央値(%)', 'サンプル日数']

            # Plotlyでマウスオーバー対応のグラフを作成
            fig = px.line(
                intraday_avg, 
                x='時刻', 
                y='平均変化率(%)', 
                title=f"{ticker} の時間帯別・平均値動き（直近 {int(max_days)} 営業日分）",
                markers=True
            )
            fig.add_hline(y=0, line_dash="dash", line_color="red")
            fig.update_layout(hovermode="x unified")
            st.plotly_chart(fig, use_container_width=True)

            # サマリー統計の表示
            st.subheader("時間帯別データ詳細")
            st.dataframe(intraday_avg.style.format({'平均変化率(%)': '{:.3f}%', '中央値(%)': '{:.3f}%'}), use_container_width=True)