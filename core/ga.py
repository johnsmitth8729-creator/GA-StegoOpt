import numpy as np
import random
from core.stego import embed_data, check_capacity, CHANNEL_ORDERS
from core.metrics import evaluate_image_quality

class StegoGA:
    def __init__(self, cover_image, payload: bytes, population_size=20, generations=10, mutation_rate=0.1):
        self.cover_image = cover_image
        self.payload = payload
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        
        # calculate max start_pos and stride based on payload length
        rows, cols, _ = cover_image.shape
        total_pixels = rows * cols
        
        # Need enough capacity: available_pixels = (total_pixels - start) / stride >= payload_bits / 3
        # Max start theoretically = total_pixels - payload_bits / 3
        payload_bits = len(payload) * 8
        self.min_pixels_needed = payload_bits // 3 + 1
        
        # We enforce start_pos > 45 (to avoid header)
        if total_pixels - 45 < self.min_pixels_needed:
            raise ValueError("Payload too large for this image!")
            
        self.max_start_pos = max(46, total_pixels - self.min_pixels_needed)
        self.max_stride = max(1, (total_pixels - 45) // self.min_pixels_needed)
        
    def _create_individual(self):
        """Creates a single chromosome: [start_pos, stride, channel_order_idx]"""
        start_pos = random.randint(46, self.max_start_pos)
        # Recalculate max stride for this specific start_pos
        current_max_stride = max(1, (self.cover_image.shape[0]*self.cover_image.shape[1] - start_pos) // self.min_pixels_needed)
        stride = random.randint(1, current_max_stride)
        channel_order_idx = random.randint(0, len(CHANNEL_ORDERS)-1)
        
        return [start_pos, stride, channel_order_idx]
        
    def _initialize_population(self):
        self.population = [self._create_individual() for _ in range(self.population_size)]
        
    def _fitness(self, individual):
        """Calculates fitness: we want to maximize PSNR and SSIM, minimize MSE.
        Fitness = PSNR + (SSIM * 100)
        """
        start_pos, stride, channel_order_idx = individual
        
        # Validity check
        if not check_capacity(self.cover_image.shape, len(self.payload), start_pos, stride):
            return -99999.0 # Penalize heavily invalid capacities
            
        stego_img = embed_data(self.cover_image, self.payload, start_pos, stride, channel_order_idx)
        metrics = evaluate_image_quality(self.cover_image, stego_img)
        
        # PSNR is usually 30-60 dB. SSIM is 0.0-1.0. MSE is > 0
        fitness_score = metrics['psnr'] + (metrics['ssim'] * 50) - metrics['mse']
        return fitness_score
        
    def _selection(self, fitness_scores):
        """Tournament selection."""
        # Select two random individuals, pick the best
        idx1 = random.randint(0, self.population_size - 1)
        idx2 = random.randint(0, self.population_size - 1)
        
        if fitness_scores[idx1] > fitness_scores[idx2]:
            return self.population[idx1]
        else:
            return self.population[idx2]
            
    def _crossover(self, parent1, parent2):
        """Single point crossover."""
        if random.random() < 0.7: # 70% crossover probability
            point = random.randint(1, 2)
            child1 = parent1[:point] + parent2[point:]
            child2 = parent2[:point] + parent1[point:]
            return child1, child2
        return parent1, parent2
        
    def _mutate(self, individual):
        """Mutate genes randomly."""
        child = list(individual)
        if random.random() < self.mutation_rate:
            # Mutate start_pos
            child[0] = random.randint(46, self.max_start_pos)
        if random.random() < self.mutation_rate:
            # Mutate stride
            current_max_stride = max(1, (self.cover_image.shape[0]*self.cover_image.shape[1] - child[0]) // self.min_pixels_needed)
            child[1] = random.randint(1, current_max_stride)
        if random.random() < self.mutation_rate:
            # Mutate channel_order
            child[2] = random.randint(0, len(CHANNEL_ORDERS)-1)
            
        return child
        
    def run(self):
        """Runs the GA and returns the best stego image and parameters."""
        self._initialize_population()
        best_individual = None
        best_fitness = -float('inf')
        best_stego_img = None
        
        for generation in range(self.generations):
            fitness_scores = [self._fitness(ind) for ind in self.population]
            
            # Find best in current generation
            current_best_idx = np.argmax(fitness_scores)
            if fitness_scores[current_best_idx] > best_fitness:
                best_fitness = fitness_scores[current_best_idx]
                best_individual = self.population[current_best_idx]
                # Embed to get the best stego image
                best_stego_img = embed_data(self.cover_image, self.payload, *best_individual)
                
            new_population = []
            
            # Elitism: keep the best individual
            new_population.append(self.population[current_best_idx])
            
            while len(new_population) < self.population_size:
                parent1 = self._selection(fitness_scores)
                parent2 = self._selection(fitness_scores)
                
                child1, child2 = self._crossover(parent1, parent2)
                
                child1 = self._mutate(child1)
                child2 = self._mutate(child2)
                
                new_population.append(child1)
                if len(new_population) < self.population_size:
                    new_population.append(child2)
                    
            self.population = new_population
            
        return {
            'best_params': {
                'start_pos': best_individual[0],
                'stride': best_individual[1],
                'channel_order_idx': best_individual[2]
            },
            'best_fitness': best_fitness,
            'stego_image': best_stego_img
        }
