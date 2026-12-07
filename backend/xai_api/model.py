import torch
import torch.nn.functional as F
import torch.nn as nn

class ResidualBlock(nn.Module):
    def __init__(self, in_channels, out_channels, stride=1):
        super(ResidualBlock, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, stride=stride, padding=1)
        self.bn1 = nn.BatchNorm2d(out_channels)

        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, stride=1, padding=1)
        self.bn2 = nn.BatchNorm2d(out_channels)

        self.shortcut = nn.Sequential()

        if stride != 1 or in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=stride),
                nn.BatchNorm2d(out_channels)
            )
    def forward(self, x):
        residual = self.shortcut(x)
        out = F.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += residual
        out = F.relu(out)
        return out

class ResidualCustomCNN(nn.Module):

    def __init__(self, num_classes = 4):

        super(ResidualCustomCNN, self).__init__()

        self.prep = nn.Sequential(
            nn.Conv2d(3,32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2,2)
        )
    
        self.layer1 = ResidualBlock(32,64,stride=2) #out: 56x56
        self.layer2 = ResidualBlock(64,128,stride=2) #out: 28x28
        self.layer3= ResidualBlock(128,256, stride=2) #out: 14x14

        self.target_conv = nn.Conv2d(256, 512, kernel_size=3, padding=1)
        self.target_bn = nn.BatchNorm2d(512)
        self.pool = nn.MaxPool2d(2,2) #OUT: 512 x 7 x 7

        #Dropout
        self.fc1 = nn.Linear(512 * 7 * 7, 512)
        self.dropout = nn.Dropout(p= 0.6)
        self.fc2 = nn.Linear(512, num_classes)

    def forward(self, x):
        x = self.prep(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.pool(F.relu(self.target_bn(self.target_conv(x))))

        x = torch.flatten(x, 1)

        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.fc2(x)

        return x

    def get_target_layer(self):
        return self.target_conv


