import torch
import torch.nn as nn
import torch.nn.functional as F

# -------------------------
# Basic Residual Block
# -------------------------
class BasicBlock(nn.Module):
    expansion = 1
    def __init__(self, in_channels, out_channels, stride=1, downsample=None):
        super(BasicBlock, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3,
                               stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3,
                               stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.downsample = downsample
        self.stride = stride

    def forward(self, x):
        identity = x
        out = self.conv1(x)
        out = self.bn1(out)
        out = F.relu(out)
        out = self.conv2(out)
        out = self.bn2(out)
        if self.downsample is not None:
            identity = self.downsample(x)
        out = out + identity
        out = F.relu(out)
        return out

# -------------------------
# ResNet18 for Multi-Task Learning
# -------------------------
class ResNet18_dpp(nn.Module):
    def __init__(self, num_tasks, num_classes_per_task, task_widths=None):
        super(ResNet18_dpp, self).__init__()
        self.in_channels = 64
        self.num_tasks = num_tasks
        self.conv1 = nn.Conv2d(3, 64, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.layer1 = self._make_layer(BasicBlock, 64, 2, stride=1)
        self.layer2 = self._make_layer(BasicBlock, 128, 2, stride=2)
        self.layer3 = self._make_layer(BasicBlock, 256, 2, stride=2)
        self.layer4 = self._make_layer(BasicBlock, 512, 2, stride=2)
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        widths = [num_classes_per_task] * num_tasks if task_widths is None else list(task_widths)
        if len(widths) != num_tasks or any(type(w) is not int or w < 1 for w in widths):
            raise ValueError('invalid task head widths')
        self.heads = nn.ModuleList([
            nn.Linear(512 * BasicBlock.expansion, width) for width in widths
        ])

    def _make_layer(self, block, out_channels, blocks, stride=1):
        downsample = None
        if stride != 1 or self.in_channels != out_channels * block.expansion:
            downsample = nn.Sequential(
                nn.Conv2d(self.in_channels, out_channels * block.expansion,
                          kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels * block.expansion),
            )
        layers = []
        layers.append(block(self.in_channels, out_channels, stride, downsample))
        self.in_channels = out_channels * block.expansion
        for _ in range(1, blocks):
            layers.append(block(self.in_channels, out_channels))
        return nn.Sequential(*layers)

    def features(self, x):
        x = self.conv1(x)
        x = self.bn1(x)
        x = F.relu(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)
        x = self.avgpool(x)
        return torch.flatten(x, 1)

    def head_for(self, task_id):
        return self.heads[task_id]

    def forward(self, x, task_id=0):
        return self.head_for(task_id)(self.features(x))


class ResNet18_incremental(ResNet18_dpp):
    """One shared classifier for class- or domain-incremental learning."""
    def __init__(self, initial_classes, num_classes=100, grow_by=20):
        if not 1 <= initial_classes <= num_classes or grow_by < 1:
            raise ValueError("invalid incremental classifier dimensions")
        super().__init__(num_tasks=1, num_classes_per_task=initial_classes)
        self.shared_head = True
        self.num_classes = int(num_classes)
        self.grow_by = int(grow_by)
        self.heads = _SharedHeadList(list(self.heads))

    def head_for(self, task_id):
        # task_id is intentionally ignored: inference has one shared head.
        return self.heads[0]

    @property
    def output_classes(self):
        return self.heads[0].out_features

    def expand_head(self, new_classes, seed):
        old = self.heads[0]
        if new_classes < old.out_features or new_classes > self.num_classes:
            raise ValueError("incremental classifier may only grow within its declared class range")
        if new_classes == old.out_features:
            return False
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(int(seed))
            new = nn.Linear(old.in_features, int(new_classes), bias=old.bias is not None)
        new = new.to(device=old.weight.device, dtype=old.weight.dtype)
        with torch.no_grad():
            new.weight[:old.out_features].copy_(old.weight)
            if old.bias is not None:
                new.bias[:old.out_features].copy_(old.bias)
        self.heads[0] = new
        return True


class _SharedHeadList(nn.ModuleList):
    """Compatibility indexing for existing signal adapters expecting heads[t]."""
    def __getitem__(self, index):
        if isinstance(index, int):
            return super().__getitem__(0)
        return super().__getitem__(index)
