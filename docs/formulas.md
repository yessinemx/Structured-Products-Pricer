# Formules mathématiques

## 1. Produits élémentaires

### Zero-Coupon Bond
$$P = F \cdot e^{-rT}$$

### Option Vanilla Européenne (Black-Scholes)
$$d_1 = \frac{\ln(S/K) + (r - q + \frac{\sigma^2}{2})T}{\sigma\sqrt{T}}, \quad d_2 = d_1 - \sigma\sqrt{T}$$

$$C = Se^{-qT}\mathcal{N}(d_1) - Ke^{-rT}\mathcal{N}(d_2)$$
$$P = Ke^{-rT}\mathcal{N}(-d_2) - Se^{-qT}\mathcal{N}(-d_1)$$

## 2. Grecs analytiques (Call)

| Grec | Formule |
|------|---------|
| Δ | $e^{-qT}\mathcal{N}(d_1)$ |
| Γ | $\frac{e^{-qT}\phi(d_1)}{S\sigma\sqrt{T}}$ |
| ν (Vega) | $Se^{-qT}\phi(d_1)\sqrt{T}$ |
| θ | $-\frac{Se^{-qT}\phi(d_1)\sigma}{2\sqrt{T}} - rKe^{-rT}\mathcal{N}(d_2) + qSe^{-qT}\mathcal{N}(d_1)$ |
| ρ | $KTe^{-rT}\mathcal{N}(d_2)$ |

## 3. Obligation à coupons

$$P = \sum_{i=1}^{n} C_i e^{-r t_i}, \quad \text{Duration} = \frac{\sum_i t_i C_i e^{-r t_i}}{P}$$

## 4. Swap (par rate)

$$\text{Annuity} = \Delta t \sum_{i=1}^{n} e^{-r t_i}, \quad r_{\text{par}} = \frac{1 - e^{-rT}}{A}$$
$$V_{\text{swap}} = N \cdot A \cdot (r_{\text{par}} - r_{\text{fixed}})$$

## 5. Nelson-Siegel

$$y(T) = \beta_0 + \beta_1 \frac{1-e^{-T/\tau}}{T/\tau} + \beta_2 \left(\frac{1-e^{-T/\tau}}{T/\tau} - e^{-T/\tau}\right)$$

## 6. Modèle de Heston

$$dS = \mu S\,dt + \sqrt{v}\,S\,dW_S$$
$$dv = \kappa(\theta - v)\,dt + \xi\sqrt{v}\,dW_v, \quad dW_S dW_v = \rho\,dt$$

Prix obtenu par intégration de la fonction caractéristique (Carr-Madan / Heston 1993).

## 7. Autocallable (Monte Carlo)

$$V_0 = e^{-rT}\mathbb{E}\left[\text{Payoff}(S_{t_1},\ldots,S_{t_n})\right]$$

Avec rappel anticipé si $S_{t_i} \geq B_{\text{ac}} \cdot S_0$ et protection partielle à maturité si $S_T < B_{\text{prot}} \cdot S_0$.
