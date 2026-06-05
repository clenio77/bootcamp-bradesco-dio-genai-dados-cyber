import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import xgboost as xgb
import numpy as np

# Inicializar FastAPI
app = FastAPI(
    title="API de Detecção de Fraude em Cartões de Crédito",
    description="API para classificação em tempo real de transações usando o modelo XGBoost campeão.",
    version="1.0.0"
)

# Caminho do modelo
MODEL_PATH = "xgb_model.json"

# Instância global do modelo
xgb_model = None

@app.on_event("startup")
def load_model():
    global xgb_model
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Arquivo do modelo '{MODEL_PATH}' não encontrado. Por favor, treine e salve o modelo no notebook primeiro.")
    
    # Inicializar e carregar o classificador XGBoost
    xgb_model = xgb.XGBClassifier()
    xgb_model.load_model(MODEL_PATH)
    print("Modelo XGBoost carregado com sucesso para produção!")

# Modelo Pydantic para validação de entrada de dados
class TransactionData(BaseModel):
    # As features V1 a V28 do PCA
    V1: float = Field(..., description="Componente principal V1")
    V2: float = Field(..., description="Componente principal V2")
    V3: float = Field(..., description="Componente principal V3")
    V4: float = Field(..., description="Componente principal V4")
    V5: float = Field(..., description="Componente principal V5")
    V6: float = Field(..., description="Componente principal V6")
    V7: float = Field(..., description="Componente principal V7")
    V8: float = Field(..., description="Componente principal V8")
    V9: float = Field(..., description="Componente principal V9")
    V10: float = Field(..., description="Componente principal V10")
    V11: float = Field(..., description="Componente principal V11")
    V12: float = Field(..., description="Componente principal V12")
    V13: float = Field(..., description="Componente principal V13")
    V14: float = Field(..., description="Componente principal V14")
    V15: float = Field(..., description="Componente principal V15")
    V16: float = Field(..., description="Componente principal V16")
    V17: float = Field(..., description="Componente principal V17")
    V18: float = Field(..., description="Componente principal V18")
    V19: float = Field(..., description="Componente principal V19")
    V20: float = Field(..., description="Componente principal V20")
    V21: float = Field(..., description="Componente principal V21")
    V22: float = Field(..., description="Componente principal V22")
    V23: float = Field(..., description="Componente principal V23")
    V24: float = Field(..., description="Componente principal V24")
    V25: float = Field(..., description="Componente principal V25")
    V26: float = Field(..., description="Componente principal V26")
    V27: float = Field(..., description="Componente principal V27")
    V28: float = Field(..., description="Componente principal V28")
    # O valor normalizado da transação
    Amount_Scaled: float = Field(..., description="Valor da transação normalizado (StandardScaler)")

    class Config:
        json_schema_extra = {
            "example": {
                "V1": -1.359807, "V2": -0.072781, "V3": 2.536347, "V4": 1.378155,
                "V5": -0.338321, "V6": 0.462388, "V7": 0.239599, "V8": 0.098698,
                "V9": 0.363787, "V10": 0.090794, "V11": -0.551600, "V12": -0.617801,
                "V13": -0.991390, "V14": -0.311169, "V15": 1.468177, "V16": -0.470401,
                "V17": 0.207971, "V18": 0.025791, "V19": 0.403993, "V20": 0.251412,
                "V21": -0.018307, "V22": 0.277838, "V23": -0.110474, "V24": 0.066928,
                "V25": 0.128539, "V26": -0.189115, "V27": 0.133558, "V28": -0.021053,
                "Amount_Scaled": 0.244964
            }
        }

@app.post("/predict", summary="Classificar Transação")
def predict_transaction(data: TransactionData):
    global xgb_model
    if xgb_model is None:
        raise HTTPException(status_code=503, detail="Modelo não carregado corretamente.")

    try:
        # Converter os dados do payload para o formato esperado pelo modelo (numpy array shape (1, 29))
        features = [
            data.V1, data.V2, data.V3, data.V4, data.V5, data.V6, data.V7, data.V8,
            data.V9, data.V10, data.V11, data.V12, data.V13, data.V14, data.V15, data.V16,
            data.V17, data.V18, data.V19, data.V20, data.V21, data.V22, data.V23, data.V24,
            data.V25, data.V26, data.V27, data.V28, data.Amount_Scaled
        ]
        
        # O modelo XGBoost espera dados tabulares em formato numpy bidimensional
        X_input = np.array(features).reshape(1, -1)
        
        # Realizar a predição da classe (0 = Legítima, 1 = Fraude)
        pred = int(xgb_model.predict(X_input)[0])
        
        # Realizar a predição das probabilidades de classe
        probabilities = xgb_model.predict_proba(X_input)[0]
        prob_legit = float(probabilities[0])
        prob_fraud = float(probabilities[1])

        return {
            "prediction": pred,
            "prediction_label": "Fraude" if pred == 1 else "Legítima",
            "probability_fraud": prob_fraud,
            "probability_legit": prob_legit,
            "status": "APPROVED" if pred == 0 else "BLOCKED"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno de inferência: {str(e)}")

@app.get("/health", summary="Checagem de Saúde")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": xgb_model is not None,
        "api_version": "1.0.0"
    }
