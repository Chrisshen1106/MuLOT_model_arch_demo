export const inferenceSteps = ['enrollment', 'match', 'decision']

export const duration = { split: 6500, batch: 8000, affine: 7500, encoder: 8500, grca: 8500, vicreg: 11000,
  identity: 7500, cotuplet: 10000, gaussian: 7500, local: 11500, update: 10000, enrollment: 7500,
  match: 11500, decision: 10500 }

const tex = String.raw
const transport = [
  tex`I=\operatorname{clip}(1-X,0,1),\quad m_i=\operatorname{AAP}_{4\times8}(I)_i`,
  tex`a_i=\frac{\max(10^{-4},m_i\mathbf{1}[m_i\geq0.05\max_k m_k])}{\sum_j\max(10^{-4},m_j\mathbf{1}[m_j\geq0.05\max_k m_k])}`,
  tex`C_{ij}=1-\langle\hat f_i,\hat g_j\rangle+0.05\,\operatorname{mean}\big((u_i-u_j)^2\big)`,
  tex`\begin{aligned}K&=-C/0.07\\\alpha_i&=\log a_i-\operatorname{LSE}_j(K_{ij}+\beta_j)\\\beta_j&=\log b_j-\operatorname{LSE}_i(K_{ij}+\alpha_i)\\P_{ij}&=\exp(K_{ij}+\alpha_i+\beta_j)\end{aligned}`,
  tex`\bar P=\tfrac12(P_{x\to y}+P_{y\to x}^{\mathsf T}),\qquad d_\ell=\langle\bar P,C\rangle`,
]

export const formulas = {
  split: [tex`\mathcal W_{\rm train}\cap\mathcal W_{\rm test}=\varnothing,\qquad 238=213+25`,
    tex`\mathcal D_{\rm train}=\{x:\operatorname{writer}(x)\in\mathcal W_{\rm train},\ x\text{ is genuine}\}`],
  batch: [tex`B=P\cdot M\cdot K=8\cdot2\cdot3=48,\qquad 2B=96`,
    tex`\mathcal P_i=\{j\ne i:n_j=n_i\},\qquad\mathcal N_i=\{j:w_j\ne w_i\}`],
  affine: [tex`X=\operatorname{BilinearResize}_{150\times220}(\operatorname{Gray}(x))/255`,
    tex`X^{(v)}=\operatorname{Affine}_{\theta_v,t_v,s_v,h_v}(X),\quad v\in\{A,B\}`,
    tex`\theta_v,h_v\in[-2^\circ,2^\circ],\quad s_v\in[0.97,1.03],\quad |t_v|\lesssim0.015\,(W,H)`],
  encoder: [tex`F_2\in\mathbb R^{B'\times256\times34\times51},\quad F_3,F_4\in\mathbb R^{B'\times384\times34\times51}`,
    tex`S=\phi_2(F_2)\odot\phi_3(F_3),\quad U_G=S\odot\psi_G(F_4),\quad U_R=S\odot\psi_R(F_4)`,
    tex`U_G,U_R,S\in\mathbb R^{B'\times256\times16\times25},\qquad B'=2B`],
  grca: [tex`\begin{aligned}
      d_b &= \operatorname{GAP}(U_b)\in\mathbb R^{256},\quad b\in\{G,R\}\\
      r_b &= \operatorname{ReLU}(W_1d_b+b_1)\in\mathbb R^{32}\\
      A &= \sigma\bigl(W_2(r_G\odot r_R)+b_2\bigr)\in[0,1]^{256}
    \end{aligned}`,
    tex`V_G=A\odot U_G,\quad V_R=A\odot U_R,\quad V_G,V_R\in\mathbb R^{256\times16\times25}`,
    tex`\begin{aligned}
      M_0 &= V_G\\
      (M_1,M_2,M_3) &= \bigl(V_R[:,:,i:i+13]\bigr)_{i\in(0,6,12)}\\
      (M_4,M_5,M_6) &= \bigl(V_R[:,j:j+8,:]\bigr)_{j\in(0,4,8)}
    \end{aligned}`,
    tex`\begin{aligned}
      p_h &= \operatorname{GAP}(M_h)\in\mathbb R^{256}\\
      e_h &= W_f\operatorname{L2Norm}(p_h)+b_f\in\mathbb R^{1024}\\
      W_f &\in\mathbb R^{1024\times256},\quad e=[e_0;\ldots;e_6]\in\mathbb R^{7168}
    \end{aligned}`],
  vicreg: [
    tex`Z^v=\mathrm{Projector}_{1024\to256\to128}(e^v_0)\in\mathbb R^{48\times128},\quad C^v=\frac{(Z^v-\overline Z^v)^\top(Z^v-\overline Z^v)}{B-1}`,
    tex`L_{\rm inv}=\frac{\|Z^A-Z^B\|_F^2}{Bd}`,
    tex`L_{\rm var}=\frac1{2d}\sum_{v,j}\left[1-\sqrt{\operatorname{Var}_B(Z^v_{:j})+10^{-4}}\right]_+`,
    tex`L_{\rm cov}=\frac1d\sum_v\sum_{j\ne k}(C^v_{jk})^2,\quad L_{\rm VIC}=25L_{\rm inv}+25L_{\rm var}+L_{\rm cov}`,
  ],
  identity: [
    tex`\bar e_h=(e_h^A+e_h^B)/2,\qquad e^{\rm name}=[\bar e_0;\ldots;\bar e_6],\quad e^{\rm writer}=\tfrac17\sum_h\bar e_h`,
    tex`a^{(t)}_{ic}=16\langle \widehat e^{(t)}_i,\widehat w^{(t)}_c\rangle,\qquad q^{(t)}_{ic}=0.9\,\mathbf1[c=y^t_i]+0.1/K_t`,
    tex`L_t=-\frac1B\sum_{i,c} q^{(t)}_{ic}\log\operatorname{softmax}(a^{(t)}_i)_c,\quad K_{\rm name}=795,\quad K_{\rm writer}=213`,
  ],
  cotuplet: [
    tex`\begin{aligned}
      \bar e_{ih}&=\tfrac12(e_{ih}^{A}+e_{ih}^{B})\in\mathbb R^{1024}\\
      d_{ijh}&=\|\bar e_{ih}-\bar e_{jh}\|_2^2\\
      p_{\max}&=\max P_{ih},\qquad n_{\min}=\min N_{ih}
    \end{aligned}`,
    tex`A_{ih}=\{p-n_{\min}\mid p\in P_{ih},\ p-n_{\min}\geq-0.3\}`,
    tex`D_{ih}=\{p_{\max}-n\mid n\in N_{ih},\ p_{\max}-n\geq-0.3\}`,
    tex`L_{\rm co}=\frac1B\sum_{i,h}\log\!\left(1+\sum_{u\in A_{ih}}e^u+\sum_{v\in D_{ih}}e^v\right)`,
  ],
  gaussian: [
    tex`\mu_c\leftarrow0.9\mu_c+0.1\,\operatorname{mean}_c(\bar e),\quad q_c\leftarrow0.9q_c+0.1\,\operatorname{mean}_c(\bar e^2)`,
    tex`z_c=\mu_c+0.15\sqrt{[q_c-\mu_c^2]_+}\odot\operatorname{clip}(\xi,-2,2),\qquad \xi\sim\mathcal N(0,I)`,
  ],
  local: [
    tex`F_3\in\mathbb R^{384\times34\times51},\qquad H=\operatorname{LocalHead}(F_3)\in\mathbb R^{64\times34\times51}`,
    tex`\hat f=\operatorname{L2Norm}_{64}\!\left(\operatorname{Flatten}_{HW}(\operatorname{AAP}_{4\times8}(H))^{\mathsf T}\right)\in\mathbb R^{32\times64}`,
    ...transport,
    tex`L_\ell=\tfrac12\left(\operatorname{mean}_{\mathcal P}[d_\ell-0.2]_+^2+\operatorname{mean}_{\mathcal N_4}[0.8-d_\ell]_+^2\right)`],
  update: [
    tex`L=L_{\rm co}+0.10(L_{\rm name}+L_{\rm writer})+0.02L_{\rm VIC}+w_\ell(e)L_\ell`,
    tex`w_\ell(e)=0.2\min(1,\max(0,(e-5)/10)),\quad g=\nabla_\theta L,\quad g'=g\min(1,5/\|g\|_2)`,
    tex`\theta^+=\operatorname{AdamW}(\theta,g',\eta,\lambda=10^{-4}),\qquad \theta_{\rm EMA}^+=0.995\theta_{\rm EMA}+0.005\theta^+`,
  ],
  enrollment: [tex`20=12_{\rm reserved}+8_{\rm genuine\ queries},\qquad R=\{r_1,\ldots,r_{10}\}`],
  match: [
    tex`d_g(x,y)=\sum_{h=0}^{6}\|e_h(x)-e_h(y)\|_2^2`,
    transport[2], transport[4],
    tex`z_k=\frac{d_k-\mu_k^+}{\mu_k^--\mu_k^+},\quad s(x,y)=0.75z_g+0.25z_\ell`,
  ],
  decision: [tex`S(y)=\frac1{10}\sum_{i=1}^{10}s(r_i,y),\qquad \operatorname{Accept}(y)\iff S(y)<\tau`],
}

export const fmt = (value, digits = 4) => Number(value).toFixed(digits)
export const pct = (value, digits = 1) => fmt(100 * value, digits) + '%'
