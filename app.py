import streamlit as st
import pandas as pd
from streamlit_gsheets import GSheetsConnection
from datetime import datetime

# Setup Halaman
st.set_page_config(page_title="Kontrakan Hub", page_icon="🏠", layout="centered")

# Koneksi ke Database Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

# --- LINK SHEETS ---
url_sheets = "https://docs.google.com/spreadsheets/d/1aqMUTSdZu-AQd-SXdR7vahpnENOT2bU-dLQ5ctyf2Eg/edit"

# Tarik Data dari Sheets
df_keuangan = conn.read(spreadsheet=url_sheets, worksheet="Keuangan").dropna(how="all")
df_piket = conn.read(spreadsheet=url_sheets, worksheet="Piket").dropna(how="all")
df_notes = conn.read(spreadsheet=url_sheets, worksheet="Notes").dropna(how="all")

st.title("🏠 Dashboard Kontrakan")

# Navigasi Tab
tab1, tab2, tab3, tab4 = st.tabs(["💰 Input Pengeluaran", "💳 Cek Utang", "🧹 Jadwal Piket", "📝 Notes"])

# --- TAB 1: INPUT PENGELUARAN ---
with tab1:
    st.header("Catat Pengeluaran Baru")
    
    with st.form("form_pengeluaran", clear_on_submit=True):
        col1, col2 = st.columns(2)
        pembayar = col1.selectbox("Siapa yang bayar?", ["Christian", "Rifiandi", "Nickolas"])
        nominal = col2.number_input("Nominal (Rp)", min_value=0, step=1000)
        keterangan = st.text_input("Untuk beli apa? (misal: Galon, Token Listrik)")
        submit = st.form_submit_button("Simpan Pengeluaran")
        
        if submit and nominal > 0 and keterangan:
            data_baru = pd.DataFrame({
                "Tanggal": [datetime.now().strftime("%Y-%m-%d")],
                "Pembayar": [pembayar],
                "Keterangan": [keterangan],
                "Nominal": [nominal]
            })
            
            df_updated = pd.concat([df_keuangan, data_baru], ignore_index=True)
            conn.update(spreadsheet=url_sheets, worksheet="Keuangan", data=df_updated)
            st.success("Data berhasil dicatat!")
            st.rerun()

    st.write("---")
    st.write("**Histori Pengeluaran**")
    st.dataframe(df_keuangan, use_container_width=True)

# --- TAB 2: CEK UTANG (Logika 3 Orang) ---
with tab2:
    st.header("Kalkulasi Utang Piutang")
    st.write("Total pengeluaran dibagi rata untuk 3 orang.")
    
    if not df_keuangan.empty:
        df_keuangan['Nominal'] = pd.to_numeric(df_keuangan['Nominal'])
        
        pengeluaran = df_keuangan.groupby('Pembayar')['Nominal'].sum().to_dict()
        penghuni = ["Christian", "Rifiandi", "Nickolas"]
        
        for p in penghuni:
            if p not in pengeluaran:
                pengeluaran[p] = 0
                
        total_semua = sum(pengeluaran.values())
        patungan_per_orang = total_semua / len(penghuni)
        
        col1, col2 = st.columns(2)
        col1.metric("Total Pengeluaran", f"Rp {total_semua:,.0f}")
        col2.metric("Beban per Orang", f"Rp {patungan_per_orang:,.0f}")
        
        st.write("---")
        st.write("**Total yang sudah dibayarkan:**")
        for p in penghuni:
            st.write(f"- {p}: Rp {pengeluaran[p]:,.0f}")
            
        st.write("---")
        st.subheader("Penyelesaian Utang:")
        
        balances = {p: pengeluaran[p] - patungan_per_orang for p in penghuni}
        kreditur = {p: b for p, b in balances.items() if b > 1} 
        debitur = {p: -b for p, b in balances.items() if b < -1} 
        
        settlements = []
        for d_name, d_amount in list(debitur.items()):
            for k_name, k_amount in list(kreditur.items()):
                if d_amount <= 0: break
                if k_amount <= 0: continue
                
                settle_amount = min(d_amount, k_amount)
                settlements.append(f"💸 **{d_name}** -> **{k_name}**: **Rp {settle_amount:,.0f}**")
                
                d_amount -= settle_amount
                debitur[d_name] = d_amount
                kreditur[k_name] -= settle_amount
                
        if settlements:
            for s in settlements:
                st.warning(s)
        else:
            st.success("🎉 Semua lunas!")
    else:
        st.info("Belum ada data pengeluaran.")

# --- TAB 3: JADWAL PIKET ---
with tab3:
    st.header("Jadwal Bersih-bersih")
    
    tabel_piket = st.data_editor(
        df_piket,
        column_config={
            "Penanggung Jawab": st.column_config.SelectboxColumn("Penanggung Jawab", options=["Christian", "Rifiandi", "Nickolas"]),
            "Status": st.column_config.SelectboxColumn("Status Pekerjaan", options=["Belum", "Selesai"])
        },
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic"
    )
    
    if st.button("Update Database Piket"):
        conn.update(spreadsheet=url_sheets, worksheet="Piket", data=tabel_piket)
        st.success("Jadwal berhasil diperbarui!")
        st.rerun()

# --- TAB 4: KANBAN NOTES ---
with tab4:
    st.header("📝 Kanban Notes")
    
    # 1. Pastikan Data Bertipe String (Fix Error FLOAT yang tadi)
    if not df_notes.empty:
        df_notes['Tanggal'] = df_notes['Tanggal'].astype(str).replace('nan', '')
        df_notes['Notes'] = df_notes['Notes'].astype(str).replace('nan', '')
        df_notes['Status'] = df_notes['Status'].astype(str).replace('nan', 'To Do')
    else:
        df_notes = pd.DataFrame(columns=['Tanggal', 'Notes', 'Status'], dtype=str)

    # 2. Form Tambah Catatan Baru
    with st.form("form_tambah_note", clear_on_submit=True):
        st.write("**➕ Tambah Catatan Baru**")
        col_tgl, col_note, col_stat = st.columns([1, 2, 1])
        new_tgl = col_tgl.date_input("Tanggal")
        new_note = col_note.text_input("Catatan / Tugas")
        new_stat = col_stat.selectbox("Status", ["To Do", "In Progress", "Done"])
        btn_submit = st.form_submit_button("Tambahkan")
        
        if btn_submit and new_note:
            data_baru = pd.DataFrame({
                "Tanggal": [new_tgl.strftime("%Y-%m-%d")],
                "Notes": [new_note],
                "Status": [new_stat]
            })
            df_notes = pd.concat([df_notes, data_baru], ignore_index=True)
            conn.update(spreadsheet=url_sheets, worksheet="Notes", data=df_notes)
            st.success("Catatan ditambahkan!")
            st.rerun()

    st.write("---")
    
    # 3. KANBAN BOARD (3 Kolom Grid)
    col_todo, col_prog, col_done = st.columns(3)
    col_todo.subheader("📌 To Do")
    col_prog.subheader("⏳ In Progress")
    col_done.subheader("✅ Done")
    
    # Render setiap baris data menjadi sebuah "Kartu"
    for idx, row in df_notes.iterrows():
        status = row['Status']
        
        # Tentukan kartu ini masuk ke kolom yang mana
        if status == "To Do": 
            target_col = col_todo
        elif status == "In Progress": 
            target_col = col_prog
        else: 
            target_col = col_done
        
        with target_col:
            # Membuat kotak (card) berbingkai
            with st.container(border=True):
                st.caption(f"📅 {row['Tanggal']}")
                st.write(f"**{row['Notes']}**")
                
                # Membagi area bawah kartu untuk interaksi (Dropdown & Tombol Hapus)
                c1, c2 = st.columns([7, 3])
                
                # Dropdown untuk pindah kolom secara otomatis
                new_status = c1.selectbox(
                    "Pindah",
                    options=["To Do", "In Progress", "Done"],
                    index=["To Do", "In Progress", "Done"].index(status) if status in ["To Do", "In Progress", "Done"] else 0,
                    key=f"status_{idx}",
                    label_visibility="collapsed" # Sembunyikan label agar lebih rapi
                )
                
                # Jika status diubah, langsung update Sheets & Rerun
                if new_status != status:
                    df_notes.at[idx, 'Status'] = new_status
                    conn.update(spreadsheet=url_sheets, worksheet="Notes", data=df_notes)
                    st.rerun()
                    
                # Tombol hapus kartu (menggunakan ikon tong sampah)
                if c2.button("🗑️", key=f"del_{idx}"):
                    df_notes = df_notes.drop(idx)
                    conn.update(spreadsheet=url_sheets, worksheet="Notes", data=df_notes)
                    st.rerun()