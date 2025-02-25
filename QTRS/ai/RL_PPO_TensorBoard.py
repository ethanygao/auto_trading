from torch.utils.tensorboard import SummaryWriter

class PPOTrainer:
    def __init__(self, env, state_dim=10):
        self.writer = SummaryWriter(log_dir='runs/PPO_Trader')  # 创建日志记录器[3,7](@ref)
        self.model = ActorCritic(state_dim)
        # ...其他初始化代码...

    def collect_experience(self, episodes=10):
        """收集经验时记录奖励"""
        episode_rewards = []
        for _ in range(episodes):
            # ...原有代码...
            episode_rewards.append(np.sum(rewards))
        
        # 记录奖励统计量
        self.writer.add_scalar('Reward/Mean', np.mean(episode_rewards), self.epoch)
        self.writer.add_scalar('Reward/Max', np.max(episode_rewards), self.epoch)
        self.writer.add_scalar('Reward/Min', np.min(episode_rewards), self.epoch)

    def update(self, epochs=4):
        """参数更新时记录训练指标"""
        for _ in range(epochs):
            # ...原有代码...
            
            # 记录损失函数
            self.writer.add_scalar('Loss/Total', total_loss.item(), self.step)
            self.writer.add_scalar('Loss/Policy', policy_loss.item(), self.step)
            self.writer.add_scalar('Loss/Value', value_loss.item(), self.step)
            
            # 记录熵值
            self.writer.add_scalar('Entropy', entropy.item(), self.step)
            
            # 记录梯度信息
            for name, param in self.model.named_parameters():
                self.writer.add_histogram(f'Gradients/{name}', param.grad, self.step)
            
            self.step += 1
        
        # 记录策略比率
        self.writer.add_histogram('Policy Ratios', ratio.detach(), self.epoch)
        
        # 记录优势估计
        self.writer.add_scalar('Advantage/Mean', advantages.mean(), self.epoch)
        self.writer.add_scalar('Advantage/Std', advantages.std(), self.epoch)
        
        self.epoch += 1

 # 训练完成后关闭记录器
trainer.writer.close()