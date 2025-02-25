import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
from torch.distributions import Normal
from collections import deque

class TradingEnv:  # 需对接DataEngine
    def __init__(self, data_engine):
        self.data = data_engine
        self.position = 0  # 持仓比例(0-1)
        self.balance = 1e6  # 初始资金
        self.current_step = 0
        
    def _get_state(self):
        """获取包含市场状态和持仓状态的特征向量"""
        features = [
            self.data.realtime_data['close'],  # 最新价格
            self.data.realtime_data['volume'],  # 成交量
            self.position,  # 当前持仓
            self.balance  # 可用资金
        ]
        return np.concatenate(features)

    def step(self, action):
        """执行交易动作并返回reward"""
        # action包含[操作方向(-1到1), 仓位比例(0-1)]
        direction, position = action
        new_position = self.position + direction * position
        
        # 计算收益
        price_change = self.data.get_price_change()  # 获取价格变动
        reward = self.position * price_change  # 持仓收益
        
        # 更新状态
        self.current_step += 1
        done = self.current_step >= len(self.data)
        return self._get_state(), reward, done, {}

class ActorCritic(nn.Module):
    def __init__(self, state_dim):
        super().__init__()
        # 共享特征提取层
        self.feature = nn.Sequential(
            nn.Linear(state_dim, 256),
            nn.ReLU(),
            nn.LayerNorm(256)
        )
        # Actor网络
        self.actor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 2)  # 输出均值和方差
        )
        # Critic网络
        self.critic = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1)
        )

    def forward(self, x):
        features = self.feature(x)
        mu, log_std = self.actor(features).chunk(2, dim=-1)
        std = log_std.exp()
        value = self.critic(features)
        return mu, std, value

class PPOTrainer:
    def __init__(self, env, state_dim=10):
        self.env = env
        self.model = ActorCritic(state_dim)
        self.optimizer = optim.Adam(self.model.parameters(), lr=3e-4)
        self.gamma = 0.99  # 折扣因子[7](@ref)
        self.lmbda = 0.95  # GAE参数[7](@ref)
        self.eps = 0.2  # PPO截断阈值[7](@ref)
        self.batch_size = 64
        self.buffer = deque(maxlen=2048)

    def collect_experience(self, episodes=10):
        """收集交易经验数据"""
        state = self.env.reset()
        for _ in range(episodes):
            mu, std, value = self.model(torch.FloatTensor(state))
            dist = Normal(mu, std)
            action = dist.sample()
            next_state, reward, done, _ = self.env.step(action.numpy())
            
            self.buffer.append((
                state, action, reward, 
                next_state, done, value.detach()
            ))
            state = next_state if not done else self.env.reset()

    def compute_gae(self, rewards, values, dones):
        """计算广义优势估计"""
        advantages = []
        last_adv = 0
        next_value = 0
        
        for t in reversed(range(len(rewards))):
            delta = rewards[t] + self.gamma * next_value * (1-dones[t]) - values[t]
            advantages.append(last_adv * self.gamma * self.lmbda * (1-dones[t]) + delta)
            next_value = values[t]
            last_adv = advantages[-1]
        return reversed(advantages)

    def update(self, epochs=4):
        """PPO参数更新"""
        states, actions, rewards, next_states, dones, old_values = zip(*self.buffer)
        
        # 转换为张量
        states = torch.FloatTensor(np.array(states))
        actions = torch.FloatTensor(np.array(actions))
        old_values = torch.cat(old_values)
        
        # 计算GAE和回报
        with torch.no_grad():
            _, _, new_values = self.model(states)
            advantages = self.compute_gae(rewards, new_values.numpy(), dones)
            returns = advantages + old_values.numpy()
        
        # 优化步骤
        for _ in range(epochs):
            indices = np.random.permutation(len(self.buffer))
            for i in indices:
                mu, std, value = self.model(states[i])
                dist = Normal(mu, std)
                
                # 策略损失
                ratio = (dist.log_prob(actions[i]) - dist.log_prob(actions[i].detach())).exp()
                surr1 = ratio * advantages[i]
                surr2 = torch.clamp(ratio, 1-self.eps, 1+self.eps) * advantages[i]
                policy_loss = -torch.min(surr1, surr2).mean()
                
                # 价值损失
                value_loss = (value - returns[i]).pow(2).mean()
                
                # 熵正则化
                entropy = dist.entropy().mean()
                
                total_loss = policy_loss + 0.5*value_loss - 0.01*entropy
                
                self.optimizer.zero_grad()
                total_loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), 0.5)
                self.optimizer.step()

# 使用示例
if __name__ == "__main__":
    env = TradingEnv(data_engine=DataEngine())  # 需对接数据模块
    trainer = PPOTrainer(env)
    
    for epoch in range(1000):
        trainer.collect_experience()
        trainer.update()
        
        if epoch % 50 == 0:
            torch.save(trainer.model.state_dict(), f"ppo_trader_{epoch}.pth")