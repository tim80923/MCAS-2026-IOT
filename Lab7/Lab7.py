import numpy as np 
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

data = np.loadtxt("Bank_Customer.csv", skiprows=1, dtype=str, delimiter=',')

# 1. 去除掉無意義的特徵類別 (customer_id 在第 0 欄)
data = data[:, 1:]

# 2. 非數值型資料需轉換成數值型資料
# 去掉 customer_id 後，country 在第 1 欄、gender 在第 2 欄
for col in [1, 2]:
    unique_vals = np.unique(data[:, col])
    for idx, val in enumerate(unique_vals):
        data[data[:, col] == val, col] = str(idx)

# 將字串陣列轉換為浮點數 (float)
data = data.astype(float)

# 切分特徵 (X) 與預測目標 (y - 最後一欄 churn)
X = data[:, :-1]
y = data[:, -1]

# 3. 標準化特徵 (StandardScaler)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# 將預處理後的特徵與標籤合併並儲存
pre_data = np.column_stack((X_scaled, y))
np.savetxt("Bank_Customer_Preprocessed.csv", pre_data, delimiter=",")


from sklearn.linear_model import LogisticRegression 
# 決策分類器
clf = LogisticRegression()

# 4. 切割 data 為 x_train, x_test, y_train, y_test (80% 訓練集, 20% 測試集)
x_train, x_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42)

# 使用訓練集來訓練我們的分類器
clf.fit(x_train, y_train)
# 測試資料集中進行預測
pred = clf.predict(x_test)

#print (pred) # 預測分類，即客戶是否流失
#print (y_test) # 分類
print(str(accuracy_score(pred, y_test) * 100) + "% ")   # 預測精度