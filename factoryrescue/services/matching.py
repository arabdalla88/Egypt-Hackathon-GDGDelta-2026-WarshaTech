from factoryrescue.services.firebase_service import FirebaseWorkshopProfile, FirebaseMatchResult, FirebaseUser
import random



class MatchingService:
    """Service for matching part requests with workshops"""
    
    # Scoring weights
    PRECISION_WEIGHT = 0.25
    MATERIAL_WEIGHT = 0.25
    RELIABILITY_WEIGHT = 0.30
    URGENCY_WEIGHT = 0.20
    
    @staticmethod
    def generate_matches(part_request):
        """
        Generate match results for a part request.
        
        Scoring Formula:
        Final Score = (Precision Score × 0.25) + (Material Score × 0.25) + 
                      (Reliability Score × 0.30) + (Urgency Boost × 0.20)
        """
        # Get all workshops from Firebase
        workshops = FirebaseWorkshopProfile.get_all_workshops()
        
        matches = []
        
        for workshop in workshops:
            # Calculate individual scores
            precision_score = MatchingService._calculate_precision_score(
                workshop, part_request.get('tolerance')
            )
            
            material_score = MatchingService._calculate_material_score(
                workshop, part_request.get('material')
            )
            
            reliability_score = workshop.get('reliability_score', 0) or 0
            
            urgency_score = MatchingService._calculate_urgency_score(
                part_request.get('urgency_level')
            )
            
            # Calculate final compatibility score
            compatibility_score = (
                precision_score * MatchingService.PRECISION_WEIGHT +
                material_score * MatchingService.MATERIAL_WEIGHT +
                reliability_score * MatchingService.RELIABILITY_WEIGHT +
                urgency_score * MatchingService.URGENCY_WEIGHT
            )
            
            # Only include workshops with material compatibility
            if material_score > 0:
                # Estimate price and delivery time
                estimated_price = MatchingService._estimate_price(
                    part_request, workshop
                )
                estimated_delivery = MatchingService._estimate_delivery(
                    part_request, workshop
                )
                
                # Create match in Firebase
                match_data = FirebaseMatchResult.create_match_result(
                    part_request_id=part_request.get('id'),
                    workshop_id=workshop.get('id'),
                    compatibility_score=round(compatibility_score, 2),
                    precision_score=precision_score,
                    material_score=material_score,
                    reliability_score=reliability_score,
                    urgency_score=urgency_score,
                    estimated_price=estimated_price,
                    estimated_delivery_time=estimated_delivery,
                    recommended=False,
                    status='pending'
                )
                
                matches.append(match_data)
        
        # Sort by compatibility score descending
        matches.sort(key=lambda x: x.get('compatibility_score', 0), reverse=True)
        
        # Mark top result as recommended
        if matches:
            matches[0]['recommended'] = True
            # Update the Firebase record for the recommended match
            FirebaseMatchResult.update_match_result(matches[0]['id'], {'recommended': True})
        
        return matches

    
    @staticmethod
    def _calculate_precision_score(workshop, required_tolerance):
        """Calculate precision compatibility score"""
        if not required_tolerance:
            return 50  # Default middle score if no tolerance specified
        
        try:
            required = float(required_tolerance)
        except ValueError:
            return 50
        
        try:
            workshop_precision = float(workshop.get('max_precision')) if workshop.get('max_precision') else 0.1
        except (ValueError, TypeError):
            workshop_precision = 0.1
        
        if workshop_precision <= required:
            return 100  # Full precision capability
        elif workshop_precision <= required * 2:
            return 50  # Close enough
        else:
            return 0  # Cannot meet tolerance
    
    @staticmethod
    def _calculate_material_score(workshop, required_material):
        """Calculate material compatibility score"""
        if not workshop.get('supported_materials'):
            return 0
        
        supported_materials = workshop.get('supported_materials', '')
        if isinstance(supported_materials, list):
            supported = [m.strip().lower() for m in supported_materials]
        else:
            supported = [m.strip().lower() for m in supported_materials.split(',')]
        
        required = required_material.strip().lower() if required_material else ''
        
        # Direct match
        if required in supported:
            return 100
        
        # Partial match
        for material in supported:
            if required in material or material in required:
                return 80
        
        return 0
    
    @staticmethod
    def _calculate_urgency_score(urgency_level):
        """Calculate urgency boost score"""
        urgency_boosts = {
            'Critical': 30,
            'Medium': 15,
            'Low': 0
        }
        return urgency_boosts.get(urgency_level, 0)
    
    @staticmethod
    def _estimate_price(part_request, workshop):
        """Estimate price based on various factors"""
        base_price = 100  # Base processing fee
        
        # Material factor
        material_multipliers = {
            'steel': 1.5,
            'aluminum': 1.0,
            'brass': 1.8,
            'copper': 1.6,
            'titanium': 3.0,
            'stainless': 2.0,
            'plastic': 0.5
        }
        
        material = part_request.get('material', '').lower()
        multiplier = 1.0
        for mat, mult in material_multipliers.items():
            if mat in material:
                multiplier = mult
                break
        
        # Quantity factor (bulk discount)
        quantity = part_request.get('quantity', 1) or 1
        if quantity > 10:
            multiplier *= 0.8
        elif quantity > 5:
            multiplier *= 0.9
        
        # Precision factor
        try:
            precision = float(workshop.get('max_precision')) if workshop.get('max_precision') else 0.1
            if precision < 0.01:
                multiplier *= 1.5
            elif precision < 0.05:
                multiplier *= 1.2
        except (ValueError, TypeError):
            pass
        
        estimated = base_price * multiplier * quantity
        
        # Add some randomness for realism
        estimated *= random.uniform(0.9, 1.1)
        
        return round(estimated, 2)
    
    @staticmethod
    def _estimate_delivery(part_request, workshop):
        """Estimate delivery time in hours"""
        base_time = workshop.get('avg_delivery_time', 48) or 48
        
        # Urgency adjustment
        urgency_level = part_request.get('urgency_level', 'Medium')
        if urgency_level == 'Critical':
            base_time = min(base_time * 0.7, 24)  # Can deliver within 24 hours
        elif urgency_level == 'Medium':
            base_time = base_time * 0.85
        
        # Quantity adjustment
        quantity = part_request.get('quantity', 1) or 1
        if quantity > 20:
            base_time *= 1.3
        elif quantity > 10:
            base_time *= 1.1
        
        return max(int(base_time), 4)  # Minimum 4 hours

