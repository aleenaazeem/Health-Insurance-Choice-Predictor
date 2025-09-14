# import pandas as pd

# # === Step 1: Load cleaned codebook ===
# codebook_path = "Codebook.xlsx"
# df = pd.read_excel(codebook_path)

# # Rename columns for consistency
# df.columns = df.columns.str.strip()
# df = df.rename(columns={
#     df.columns[0]: "Question",
#     df.columns[1]: "Type",
#     df.columns[2]: "Name",
#     df.columns[3]: "Value",
#     df.columns[4]: "Label"
# })

# # === Step 2: Fill missing Q#, Type, Name ===
# df["Question"] = df["Question"].ffill()
# df["Type"] = df["Type"].ffill()
# df["Name"] = df["Name"].ffill()

# # === Step 3: Drop empty rows ===
# df = df.dropna(how="all")

# # === Step 4: Drop unnecessary questions ===
# drop_exact = ["Q2","Q56","Q9","Q10","Q11","Q13","Q14","Q17","Q18","Q25","Q27",
#               "Q42","Q43","Q44","Q67","Q48","Q49","Q52","Q58","Q59","Q60","Q61",
#               "Q62","Q63","Q64","Q70","Q71","Q72","Q74","Q75","Q76",
#               "Q78","Q84","Q85","Q86","Q90","Q91",
#               "Q96","Q97","Q100","Q101","Q103","M1","M2","M3"]

# drop_prefix = ["Q7","Q47","Q56", "Q69","Q73","Q77","Q79","Q88","Q89","Q94","Q95","CV","UV1","SV"]  # drop Q55 and all subparts

# # Drop exact matches
# df = df[~df["Question"].isin(drop_exact)]

# # Drop prefixes (e.g., Q55.1, Q55a, etc.)
# for prefix in drop_prefix:
#     df = df[~df["Question"].astype(str).str.startswith(prefix)]

# # === Step 5: Save cleaned codebook ===
# df.to_excel("Cleaned_Codebook.xlsx", index=False)
# print("✅ Cleaned codebook saved as Cleaned_Codebook.xlsx")


import pandas as pd

# --- Load codebook Excel ---
df = pd.read_excel("Cleaned_codebook.xlsx")

# --- 1) Clean spaces ---
df = df.map(lambda x: x.strip() if isinstance(x, str) else x)

# --- 2) Drop rows where both Value and Label are NaN (empty option rows) ---
df = df.dropna(subset=["Value", "Label"], how="all")

# --- 3) Ensure Value is string (for dict keys) ---
df["Value"] = df["Value"].astype(str)

# --- Function to create dictionary-like option string ---
def make_options(x):
    return "{" + ", ".join([f'{k}: "{v}"' for k, v in zip(x["Value"], x["Label"])]) + "}"

# --- 4) Group into wide format ---
wide_df = (
    df.groupby(["Question", "Type", "Name"], as_index=False)
      .apply(lambda x: pd.Series({"Options": make_options(x)}), include_groups=False)
)

# --- 5) Extract Q number and sub-number (e.g., Q8.3 -> Qnum=8, Qsub=3) ---
wide_df["Qnum"] = wide_df["Question"].str.extract(r"Q(\d+)").astype(int)
wide_df["Qsub"] = wide_df["Question"].str.extract(r"Q\d+\.(\d+)").fillna(0).astype(int)

# --- 6) Sort: parent (Q8) before Q8.1, Q8.2, ... ---
wide_df = wide_df.sort_values(["Qnum", "Qsub"]).reset_index(drop=True)

# --- 7) Merge subparts into parent ---
merged = []
for qnum, group in wide_df.groupby("Qnum"):
    parent = group[group["Qsub"] == 0].copy()
    subs = group[group["Qsub"] > 0]
    if not parent.empty:
        # If subparts exist, merge their Options into the parent
        if not subs.empty:
            parent.iloc[0, wide_df.columns.get_loc("Options")] = "{" + ", ".join(subs["Options"]) + "}"
        merged.append(parent)
    else:
        # If no parent, just append all subparts
        merged.append(subs)

final_df = pd.concat(merged, ignore_index=True)

# --- 8) Drop helper columns ---
final_df = final_df.drop(columns=["Qnum", "Qsub"])

# --- 9) Save cleaned wide codebook ---
final_df.to_excel("try_codebook_wide.xlsx", index=False)

print("✅ Cleaned, ordered codebook with merged parent-subparts saved as codebook_wide.xlsx")

